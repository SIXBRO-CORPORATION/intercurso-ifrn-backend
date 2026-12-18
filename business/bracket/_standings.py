from typing import Callable, Dict, List, Tuple
from uuid import UUID

from domain.bracket.bracket_group_team import BracketGroupTeam
from domain.enums.match_category import MatchCategory
from domain.enums.match_status import MatchStatus
from domain.match.match import Match


def _average(for_: int, against: int) -> float:

    if against == 0:
        return float("inf") if for_ > 0 else 0.0
    return for_ / against


def _head_to_head_table(
    team_ids: List[UUID], matches: List[Match]
) -> Dict[UUID, Dict[str, int]]:

    stats = {tid: {"points": 0, "wins": 0, "gf": 0, "ga": 0} for tid in team_ids}
    id_set = set(team_ids)
    for match in matches:
        if match.team1_id not in id_set or match.team2_id not in id_set:
            continue

        score1, score2 = match.result_score()
        stats[match.team1_id]["gf"] += score1
        stats[match.team1_id]["ga"] += score2
        stats[match.team2_id]["gf"] += score2
        stats[match.team2_id]["ga"] += score1

        if match.winner_id == match.team1_id:
            stats[match.team1_id]["wins"] += 1
            stats[match.team1_id]["points"] += 3
        elif match.winner_id == match.team2_id:
            stats[match.team2_id]["wins"] += 1
            stats[match.team2_id]["points"] += 3
        else:
            stats[match.team1_id]["points"] += 1
            stats[match.team2_id]["points"] += 1

    return stats


def _bucket_by(
    cluster: List[UUID], key_fn: Callable[[UUID], float]
) -> List[List[UUID]]:

    grouped: Dict[float, List[UUID]] = {}
    for tid in cluster:
        grouped.setdefault(key_fn(tid), []).append(tid)
    return [grouped[key] for key in sorted(grouped.keys(), reverse=True)]


# Nome de cada critério do Art. 28, na ordem em que é aplicado.
_CRITERIA = (
    "HEAD_TO_HEAD",
    "WINS",
    "HEAD_TO_HEAD_GOAL_DIFFERENCE",
    "HEAD_TO_HEAD_GOAL_AVERAGE",
    "GOALS_AGAINST",
    "GOAL_DIFFERENCE",
    "GOAL_AVERAGE",
    "DRAW_LOTS",
)

# Acima disso as pontuações possíveis ficam caras demais por requisição.
_MAX_SIMULATED_MATCHES = 10


def order_group_standings(
    group_teams: List[BracketGroupTeam], matches: List[Match]
) -> List[BracketGroupTeam]:
    return _rank(group_teams, matches)[0]


def tiebreak_criteria(
    group_teams: List[BracketGroupTeam], matches: List[Match]
) -> Dict[UUID, str]:
    """Para cada equipe à frente de outra com os mesmos pontos, o critério que decidiu."""
    ids = {t.team_id for t in group_teams}
    if not any(m.status == MatchStatus.FINISHED and m.team1_id in ids for m in matches):
        return {}  # sem jogo encerrado não houve desempate nenhum
    return _rank(group_teams, matches)[1]


def position_ranges(
    group_teams: List[BracketGroupTeam], matches: List[Match]
) -> Dict[UUID, Tuple[int, int]]:
    """Melhor e pior posição que cada equipe ainda pode alcançar no grupo.

    Com jogo pendente, empate em pontos deixa as duas posições em aberto: os
    critérios de desempate dependem de placares que ainda não existem.
    """
    points = {t.team_id: t.points or 0 for t in group_teams}
    pending = [
        m
        for m in matches
        if m.status != MatchStatus.FINISHED
        and m.match_category == MatchCategory.GROUP
        and m.team1_id in points
        and m.team2_id in points
    ]

    if not pending:
        ordered = order_group_standings(group_teams, matches)
        return {t.team_id: (i, i) for i, t in enumerate(ordered, start=1)}
    if len(pending) > _MAX_SIMULATED_MATCHES:
        return {tid: (1, len(points)) for tid in points}

    # Avança jogo a jogo guardando só as pontuações distintas: muito menos que 3^n.
    ids = list(points)
    states = {tuple(points.values())}
    for match in pending:
        first, second = ids.index(match.team1_id), ids.index(match.team2_id)
        states = {
            tuple(
                p + (won if i == first else lost if i == second else 0)
                for i, p in enumerate(state)
            )
            for state in states
            for won, lost in ((3, 0), (1, 1), (0, 3))
        }

    best = [len(ids)] * len(ids)
    worst = [1] * len(ids)
    for state in states:
        for i, mine in enumerate(state):
            best[i] = min(best[i], 1 + sum(p > mine for p in state))
            worst[i] = max(worst[i], sum(p >= mine for p in state))

    return {tid: (best[i], worst[i]) for i, tid in enumerate(ids)}


def _rank(
    group_teams: List[BracketGroupTeam], matches: List[Match]
) -> Tuple[List[BracketGroupTeam], Dict[UUID, str]]:

    finished_group_matches = [
        m
        for m in matches
        if m.status == MatchStatus.FINISHED
        and m.match_category == MatchCategory.GROUP
    ]

    teams_by_id = {t.team_id: t for t in group_teams}
    decided: Dict[UUID, str] = {}

    def resolve(cluster: List[UUID], criteria_used: int) -> List[UUID]:
        if len(cluster) <= 1:
            return cluster

        if criteria_used == 0:  # I - confronto direto
            mini = _head_to_head_table(cluster, finished_group_matches)
            buckets = _bucket_by(cluster, lambda tid: mini[tid]["points"])
        elif criteria_used == 1:  # II - maior número de vitórias
            buckets = _bucket_by(cluster, lambda tid: teams_by_id[tid].wins or 0)
        elif criteria_used == 2:  # III - saldo entre as equipes empatadas
            mini = _head_to_head_table(cluster, finished_group_matches)
            buckets = _bucket_by(
                cluster, lambda tid: mini[tid]["gf"] - mini[tid]["ga"]
            )
        elif criteria_used == 3:  # IV - average entre as equipes empatadas
            mini = _head_to_head_table(cluster, finished_group_matches)
            buckets = _bucket_by(
                cluster, lambda tid: _average(mini[tid]["gf"], mini[tid]["ga"])
            )
        elif criteria_used == 4:  # V - menor número de gols sofridos (geral)
            buckets = _bucket_by(
                cluster, lambda tid: -(teams_by_id[tid].goals_against or 0)
            )
        elif criteria_used == 5:  # VI - saldo geral do grupo
            buckets = _bucket_by(
                cluster, lambda tid: teams_by_id[tid].goals_difference or 0
            )
        elif criteria_used == 6:  # VII - average geral do grupo
            buckets = _bucket_by(
                cluster,
                lambda tid: _average(
                    teams_by_id[tid].goals_for or 0,
                    teams_by_id[tid].goals_against or 0,
                ),
            )
        else:  # VIII - sorteio (fora do alcance do sistema)
            ordered = sorted(cluster, key=str)
            decided.update({tid: _CRITERIA[-1] for tid in ordered[:-1]})
            return ordered

        resolved: List[UUID] = []
        for index, bucket in enumerate(buckets):
            resolved.extend(resolve(bucket, criteria_used + 1))
            if index < len(buckets) - 1:
                decided[resolved[-1]] = _CRITERIA[criteria_used]
        return resolved

    points_buckets = _bucket_by(
        list(teams_by_id.keys()), lambda tid: teams_by_id[tid].points or 0
    )

    ordered_ids: List[UUID] = []
    for bucket in points_buckets:
        ordered_ids.extend(resolve(bucket, criteria_used=0))

    return [teams_by_id[tid] for tid in ordered_ids], decided
