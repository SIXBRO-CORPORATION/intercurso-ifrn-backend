from datetime import datetime, timedelta, timezone
from uuid import UUID

from core.business.messaging.list_activity_port import ListActivityPort
from core.context import Context
from core.persistence.match.match_repository_port import MatchRepositoryPort
from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from core.persistence.team.team_member_repository_port import TeamMemberRepositoryPort
from core.persistence.team.team_repository_port import TeamRepositoryPort
from core.persistence.user.user_repository_port import UserRepositoryPort
from domain.enums.follow_target import FollowTarget
from domain.enums.match_status import MatchStatus

_WINDOW = timedelta(days=7)
_OLDEST = datetime.min.replace(tzinfo=timezone.utc)


def _aware(value: datetime | None) -> datetime | None:
    # O banco devolve timestamptz; datas sem fuso são do relógio local do servidor.
    return value.astimezone() if value else None


class ListActivityAdapter(ListActivityPort):
    """O que aconteceu com os jogos e equipes seguidos e com a própria equipe."""

    def __init__(
        self,
        follow_repository: FollowRepositoryPort,
        match_repository: MatchRepositoryPort,
        team_repository: TeamRepositoryPort,
        team_member_repository: TeamMemberRepositoryPort,
        user_repository: UserRepositoryPort,
    ):
        self.follow_repository = follow_repository
        self.match_repository = match_repository
        self.team_repository = team_repository
        self.team_member_repository = team_member_repository
        self.user_repository = user_repository

    async def execute(self, context: Context) -> list:
        user_id = context.get_property("user_id", UUID)
        since = datetime.now(timezone.utc) - _WINDOW
        follows = await self.follow_repository.list_by_user(user_id)
        my_teams = await self.team_repository.find_teams_by_user_id(user_id)

        matches = {}
        team_ids = {t.id for t in my_teams} | {f.target_id for f in follows if f.target_type == FollowTarget.TEAM}
        for team_id in team_ids:
            matches.update({m.id: m for m in await self.match_repository.find_by_team(team_id)})
        for follow in follows:
            if follow.target_type == FollowTarget.MATCH and follow.target_id not in matches:
                if match := await self.match_repository.get(follow.target_id):
                    matches[match.id] = match

        ids = {i for m in matches.values() for i in (m.team1_id, m.team2_id) if i}
        names = {t.id: t.name for t in await self.team_repository.find_by_ids(list(ids))} if ids else {}

        items = []
        for match in matches.values():
            first = names.get(match.team1_id, "A definir")
            second = names.get(match.team2_id, "A definir")
            score1, score2 = match.result_score()
            title = f"{first} {score1} x {score2} {second}"
            if match.status == MatchStatus.IN_PROGRESS:
                items.append(self._item("MATCH_LIVE", title, match.started_at, match_id=match.id))
            elif match.status == MatchStatus.FINISHED and match.finished_at and _aware(match.finished_at) >= since:
                # Vaga direta (bye) não é jogo.
                if match.team1_id and match.team2_id:
                    items.append(self._item("MATCH_FINISHED", title, match.finished_at, match_id=match.id))

        for team in my_teams:
            if team.approved_at and _aware(team.approved_at) >= since:
                title = f"{team.name} foi aprovada para a temporada"
                items.append(self._item("TEAM_APPROVED", title, team.approved_at, team_id=team.id))
            for member in await self.team_member_repository.find_members_by_team_id(team.id):
                if member.user_id == user_id:
                    if member.donation_confirmed_at and _aware(member.donation_confirmed_at) >= since:
                        title = "Sua doação foi confirmada"
                        items.append(self._item("DONATION_CONFIRMED", title, member.donation_confirmed_at, team_id=team.id))
                elif member.joined_at and _aware(member.joined_at) >= since:
                    person = await self.user_repository.get(member.user_id)
                    title = f"{person.name if person else 'Alguém'} entrou na equipe {team.name}"
                    items.append(self._item("MEMBER_JOINED", title, member.joined_at, team_id=team.id))

        return sorted(items, key=lambda item: item["at"] or _OLDEST, reverse=True)

    @staticmethod
    def _item(kind: str, title: str, at, match_id=None, team_id=None) -> dict:
        return {"type": kind, "title": title, "at": _aware(at), "match_id": match_id, "team_id": team_id}
