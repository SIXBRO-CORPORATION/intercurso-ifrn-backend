from uuid import UUID

from core.business.messaging.list_follows_port import ListFollowsPort
from core.context import Context
from core.persistence.match.match_repository_port import MatchRepositoryPort
from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from core.persistence.team.team_repository_port import TeamRepositoryPort
from domain.enums.follow_target import FollowTarget


class ListFollowsAdapter(ListFollowsPort):
    def __init__(
        self,
        follow_repository: FollowRepositoryPort,
        match_repository: MatchRepositoryPort,
        team_repository: TeamRepositoryPort,
    ):
        self.follow_repository = follow_repository
        self.match_repository = match_repository
        self.team_repository = team_repository

    async def execute(self, context: Context) -> list:
        follows = await self.follow_repository.list_by_user(context.get_property("user_id", UUID))
        matches = {
            f.target_id: await self.match_repository.get(f.target_id)
            for f in follows
            if f.target_type == FollowTarget.MATCH
        }
        team_ids = {f.target_id for f in follows if f.target_type == FollowTarget.TEAM}
        for match in matches.values():
            if match is not None:
                team_ids |= {match.team1_id, match.team2_id} - {None}
        names = {t.id: t.name for t in await self.team_repository.find_by_ids(list(team_ids))} if team_ids else {}

        items = []
        for follow in follows:
            if follow.target_type == FollowTarget.TEAM:
                name, date = names.get(follow.target_id), None
            else:
                match = matches.get(follow.target_id)
                if match is None:
                    continue  # o jogo foi excluído
                name = f"{names.get(match.team1_id, 'A definir')} x {names.get(match.team2_id, 'A definir')}"
                date = match.scheduled_date
            if name:
                items.append({"follow": follow, "name": name, "scheduled_date": date})
        return items
