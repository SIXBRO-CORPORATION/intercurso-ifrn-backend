"""Números de uma temporada encerrada, calculados a partir do que já foi registrado.

Só nomes saem daqui: nenhum outro dado pessoal entra nas respostas.
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID

from business.bracket._standings import order_group_standings
from domain.bracket.bracket_group_team import BracketGroupTeam
from domain.enums.event_type import EventType
from domain.enums.match_status import MatchStatus
from domain.enums.match_type import MatchType
from domain.match.match import Match

_SCORING = (EventType.GOAL, EventType.POINT)
_WIN_POINTS = 10
_TITLE_POINTS = 20
_WATCHER_TARGET = 5


@dataclass
class SeasonData:
    season: object
    modalities: dict = field(default_factory=dict)
    teams: dict = field(default_factory=dict)  # só equipes aprovadas
    members: dict = field(default_factory=dict)  # team_id -> [TeamMember]
    users: dict = field(default_factory=dict)
    matches: list = field(default_factory=list)
    events: dict = field(default_factory=dict)  # match_id -> [MatchEvent]
    views: list = field(default_factory=list)  # [(user_id, match_id)]


def _finished(data: SeasonData) -> list:
    matches = [
        m for m in data.matches
        if m.status == MatchStatus.FINISHED and m.team1_id in data.teams and m.team2_id in data.teams
    ]
    return sorted(matches, key=lambda m: (m.finished_at is None, m.finished_at or 0))


def _winner(match: Match) -> Optional[UUID]:
    if match.winner_id:
        return match.winner_id
    first, second = match.result_score()
    if first == second:
        return None
    return match.team1_id if first > second else match.team2_id


def _name(data: SeasonData, team_id) -> str:
    team = data.teams.get(team_id)
    return team.name if team else "A definir"


def _scores(match: Match, team_id=None) -> tuple:
    """(placar, sufixo dos pênaltis), do ponto de vista de `team_id` quando é a equipe 2."""
    score = match.result_score()
    penalties = (match.team1_penalty_score or 0, match.team2_penalty_score or 0)
    if team_id is not None and team_id == match.team2_id:
        score, penalties = score[::-1], penalties[::-1]
    suffix = f" ({penalties[0]} x {penalties[1]} nos pênaltis)" if any(penalties) else ""
    return f"{score[0]} x {score[1]}", suffix


def _score_text(match: Match, team_id) -> str:
    return "".join(_scores(match, team_id))


def _title(data: SeasonData, match: Match) -> str:
    score, penalties = _scores(match)
    return f"{_name(data, match.team1_id)} {score} {_name(data, match.team2_id)}{penalties}"


def _user_name(data: SeasonData, user_id) -> str:
    user = data.users.get(user_id)
    return user.name if user else "Atleta"


def _modality(data: SeasonData, modality_id) -> str:
    modality = data.modalities.get(modality_id)
    return modality.name if modality else "Modalidade"


def _is_goat(ranking: list, user_id) -> bool:
    return bool(ranking) and ranking[0]["user_id"] == user_id and ranking[0]["points"] > 0


def _table(matches: list) -> list:
    """Linhas de classificação montadas dos jogos, para o desempate oficial."""
    rows: dict = {}
    for match in matches:
        first, second = match.result_score()
        winner = _winner(match)
        for team_id, scored, conceded in ((match.team1_id, first, second), (match.team2_id, second, first)):
            row = rows.setdefault(team_id, BracketGroupTeam(
                team_id=team_id, points=0, wins=0, goals_for=0, goals_against=0, goals_difference=0,
            ))
            row.points += 3 if winner == team_id else 1 if winner is None else 0
            row.wins += winner == team_id
            row.goals_for += scored
            row.goals_against += conceded
            row.goals_difference += scored - conceded
    return list(rows.values())


def _champions(data: SeasonData) -> dict:
    """modality_id -> (team_id, partida decisiva ou None)."""
    champions = {}
    finished = _finished(data)
    for modality_id in data.modalities:
        teams = {t.id for t in data.teams.values() if t.modality_id == modality_id}
        matches = [m for m in finished if m.team1_id in teams]
        final = next((m for m in matches if m.match_type == MatchType.FINAL), None)
        if final is not None:
            if _winner(final):
                champions[modality_id] = (_winner(final), final)
            continue
        # Sem final (todos contra todos): a mesma ordem da classificação oficial.
        if matches:
            champions[modality_id] = (order_group_standings(_table(matches), matches)[0].team_id, None)
    return champions


def _goals(data: SeasonData) -> Counter:
    """(team_id, player_id) -> gols ou pontos."""
    return Counter(
        (event.team_id, event.player_id)
        for match in _finished(data)
        for event in data.events.get(match.id, [])
        if event.event_type in _SCORING and event.player_id
    )


def _ranking(data: SeasonData, modality_id) -> list:
    goals = _goals(data)
    champion = _champions(data).get(modality_id, (None, None))[0]
    wins = Counter(_winner(m) for m in _finished(data))
    rows = [
        {
            "user_id": member.user_id,
            "name": _user_name(data, member.user_id),
            "team_id": team.id,
            "goals": goals[(team.id, member.user_id)],
            "points": goals[(team.id, member.user_id)]
            + wins[team.id] * _WIN_POINTS
            + (_TITLE_POINTS if team.id == champion else 0),
        }
        for team in data.teams.values()
        if team.modality_id == modality_id
        for member in data.members.get(team.id, [])
    ]
    return sorted(rows, key=lambda r: (-r["points"], -r["goals"], r["name"]))


def _decisive_goal(data: SeasonData, match: Match):
    """O gol que pôs o vencedor na frente de vez."""
    # Por sets, a soma dos pontos não diz quem estava na frente.
    if match.team1_sets_won is not None:
        return None
    winner = _winner(match)
    lead, decisive = 0, None
    for event in sorted(data.events.get(match.id, []), key=lambda e: (e.clock_seconds or 0, e.created_at or datetime.min)):
        if event.event_type not in _SCORING:
            continue
        previous = lead
        lead += 1 if event.team_id == winner else -1
        if previous <= 0 < lead:
            decisive = event
    # Empate decidido nos pênaltis não tem gol da vitória.
    return decisive if lead > 0 else None


def _viewers(data: SeasonData, match_id) -> int:
    return len({user for user, match in data.views if match == match_id})


def _moment(data: SeasonData, user_id, matches: list) -> Optional[dict]:
    candidates = []
    for match in matches:
        decisive = _decisive_goal(data, match)
        for event in data.events.get(match.id, []):
            if event.player_id == user_id and event.event_type in _SCORING:
                first, second = match.result_score()
                is_decisive = decisive is event
                is_final = match.match_type == MatchType.FINAL
                candidates.append(((is_decisive, is_final, -abs(first - second), event.clock_seconds or 0), match, event))
    if not candidates:
        return None
    _, match, event = max(candidates, key=lambda c: c[0])
    return {
        "match_id": match.id,
        "title": _title(data, match),
        "minute": (event.clock_seconds or 0) // 60,
        "viewers": _viewers(data, match.id),
    }


def _watched(data: SeasonData, user_id) -> list:
    seen = {match for user, match in data.views if user == user_id}
    return [m for m in _finished(data) if m.id in seen]


def _course_matches(data: SeasonData, course: str) -> list:
    teams = {
        team_id
        for team_id, members in data.members.items()
        if any(getattr(data.users.get(m.user_id), "curso", None) == course for m in members)
    }
    return [m for m in _finished(data) if m.team1_id in teams or m.team2_id in teams]


def _styles(data: SeasonData, user_id) -> list:
    """Estilos conquistados, do mais raro para o mais comum."""
    mine = {t.id: t for t in data.teams.values() if any(m.user_id == user_id for m in data.members.get(t.id, []))}
    finished = _finished(data)
    styles = []

    for match in finished:
        if match.match_type == MatchType.FINAL and _winner(match) in mine:
            decisive = _decisive_goal(data, match)
            if decisive is not None and decisive.player_id == user_id:
                styles.append("DECISIVE")
                break

    for team in mine.values():
        ranking = _ranking(data, team.modality_id)
        best = max((r["goals"] for r in ranking), default=0)
        if best and any(r["user_id"] == user_id and r["goals"] == best for r in ranking):
            styles.append("TOP_SCORER")
        conceded = {}
        for other in data.teams.values():
            if other.modality_id != team.modality_id:
                continue
            against = [m.result_score()[1 if m.team1_id == other.id else 0] for m in finished if other.id in (m.team1_id, m.team2_id)]
            if against:
                conceded[other.id] = sum(against) / len(against)
        if len(conceded) > 1 and conceded.get(team.id) == min(conceded.values()):
            styles.append("WALL")
        if team.owner_id == user_id and len([m for m in data.members.get(team.id, []) if m.user_id != user_id]) >= 4:
            styles.append("CONNECTOR")

    watched = _watched(data, user_id)
    course = getattr(data.users.get(user_id), "curso", None)
    own = _course_matches(data, course) if course else []
    if own and {m.id for m in own} <= {m.id for m in watched}:
        styles.append("LOYAL")
    if len({data.teams[m.team1_id].modality_id for m in watched}) >= 4:
        styles.append("EVERYWHERE")
    return list(dict.fromkeys(styles))


def _athlete(data: SeasonData, user_id) -> Optional[dict]:
    teams = [t for t in data.teams.values() if any(m.user_id == user_id for m in data.members.get(t.id, []))]
    if not teams:
        return None
    champions = _champions(data)
    finished = _finished(data)
    # A retrospectiva fala da equipe em que a pessoa foi mais longe.
    team = max(teams, key=lambda t: (champions.get(t.modality_id, (None,))[0] == t.id, sum(_winner(m) == t.id for m in finished)))
    matches = [m for m in finished if team.id in (m.team1_id, m.team2_id)]
    goals = _goals(data)
    ranking = _ranking(data, team.modality_id)
    position = next(i for i, row in enumerate(ranking) if row["user_id"] == user_id)
    row = ranking[position]
    ahead = ranking[position - 1] if position else None
    modality = _modality(data, team.modality_id)
    styles = _styles(data, user_id)

    def played(match):
        home = match.team1_id == team.id
        return {
            "match_id": match.id,
            "opponent": _name(data, match.team2_id if home else match.team1_id),
            "score": _score_text(match, team.id),
            "won": _winner(match) == team.id,
            "goals": sum(
                e.player_id == user_id and e.event_type in _SCORING for e in data.events.get(match.id, [])
            ),
        }

    return {
        "name": row["name"],
        "team_id": team.id,
        "team": team.name,
        "modality": modality,
        "matches": [played(m) for m in matches],
        "goals": goals[(team.id, user_id)],
        "wins": sum(_winner(m) == team.id for m in matches),
        "titles": sum(champions.get(t.modality_id, (None,))[0] == t.id for t in teams),
        "style": styles[0] if styles else None,
        "moment": _moment(data, user_id, matches),
        "goat": _is_goat(ranking, user_id),
        "ranking": {
            "position": position + 1,
            "total": len(ranking),
            "points": row["points"],
            "gap": ahead["points"] - row["points"] if ahead else 0,
            "around": [
                {"position": i + 1, "name": r["name"], "points": r["points"], "me": r["user_id"] == user_id}
                for i, r in enumerate(ranking)
                if i == 0 or abs(i - position) <= 1
            ],
        },
    }


def me(data: SeasonData, user_id) -> dict:
    watched = _watched(data, user_id)
    finals = [m for m in _finished(data) if m.match_type == MatchType.FINAL]
    styles = _styles(data, user_id)
    athlete = _athlete(data, user_id)
    return {
        "athlete": athlete,
        "supporter": {
            "watched": len(watched),
            "finals_watched": sum(m.match_type == MatchType.FINAL for m in watched),
            "finals": len(finals),
            "course": getattr(data.users.get(user_id), "curso", None),
        },
        **({} if athlete else {"style": styles[0] if styles else None}),
    }


def campus(data: SeasonData) -> dict:
    finished = _finished(data)
    champions = []
    for modality_id, (team_id, final) in _champions(data).items():
        entry = {
            "modality": _modality(data, modality_id),
            "team_id": team_id,
            "team": _name(data, team_id),
            "score": None,
            "opponent": None,
        }
        if final is not None:
            home = final.team1_id == team_id
            entry["score"] = _score_text(final, team_id)
            entry["opponent"] = _name(data, final.team2_id if home else final.team1_id)
        champions.append(entry)
    courses = Counter(
        data.users[user].curso
        for user, _ in set(data.views)
        if user in data.users and data.users[user].curso
    )
    return {
        "season": {"id": data.season.id, "name": data.season.name, "year": data.season.year},
        "matches": len(finished),
        "points": sum(e.event_type in _SCORING for m in finished for e in data.events.get(m.id, [])),
        "viewers": len({user for user, _ in data.views}),
        "champions": champions,
        "courses": [{"name": name, "views": views} for name, views in courses.most_common(4)],
    }


def team(data: SeasonData, team_id) -> Optional[dict]:
    found = data.teams.get(team_id)
    if found is None:
        return None
    goals = _goals(data)
    matches = [m for m in _finished(data) if team_id in (m.team1_id, m.team2_id)]
    members = data.members.get(team_id, [])
    games = []
    for match in matches:
        home = match.team1_id == team_id
        games.append({
            "match_id": match.id,
            "opponent": _name(data, match.team2_id if home else match.team1_id),
            "score": _score_text(match, team_id),
            "final": match.match_type == MatchType.FINAL,
        })
    scorers = sorted(
        ({"name": _user_name(data, m.user_id), "goals": goals[(team_id, m.user_id)]} for m in members),
        key=lambda s: (-s["goals"], s["name"]),
    )
    return {
        "name": found.name,
        "modality": _modality(data, found.modality_id),
        "champion": _champions(data).get(found.modality_id, (None,))[0] == team_id,
        "created_at": found.created_at,
        "members": [_user_name(data, m.user_id) for m in members],
        "matches": games,
        "wins": sum(_winner(m) == team_id for m in matches),
        "scorers": [s for s in scorers if s["goals"]][:4],
    }


def badges(seasons: list, user_id) -> dict:
    """Selos de todas as temporadas encerradas e o progresso dos que faltam."""
    earned: dict = {}
    played_years, most_modalities = [], 0

    for data in sorted(seasons, key=lambda d: d.season.year):
        year = data.season.year
        teams = [t for t in data.teams.values() if any(m.user_id == user_id for m in data.members.get(t.id, []))]
        watched = len(_watched(data, user_id))
        keys = []
        if teams:
            played_years.append(year)
            most_modalities = max(most_modalities, len({t.modality_id for t in teams}))
            champions = _champions(data)
            if any(_is_goat(_ranking(data, t.modality_id), user_id) for t in teams):
                keys.append("GOAT")
            if any(champions.get(t.modality_id, (None,))[0] == t.id for t in teams):
                keys.append("CHAMPION")
            if any(t.owner_id == user_id for t in teams):
                keys.append("CLOSED_THE_TEAM")
            if len({t.modality_id for t in teams}) >= 2:
                keys.append("MULTISPORT")
            if len(played_years) == 3:
                keys.append("VETERAN")
        if watched >= _WATCHER_TARGET:
            keys.append("CROWD")
        keys += _styles(data, user_id)
        for key in keys:
            earned.setdefault(key, []).append(year)

    progress = [
        ("VETERAN", len(set(played_years)), 3),
        ("MULTISPORT", most_modalities, 2),
    ]
    return {
        "seasons": len(seasons),
        "earned": [{"key": key, "years": years} for key, years in earned.items()],
        "progress": [
            {"key": key, "current": current, "target": target}
            for key, current, target in progress
            if key not in earned and current
        ],
    }
