from uuid import UUID

from business.retrospective import season_stats
from business.retrospective.season_loader import SeasonLoader
from core.business.retrospective.get_team_retrospective_port import GetTeamRetrospectivePort
from core.context import Context
from domain.exceptions.business_exception import BusinessException


class GetTeamRetrospectiveAdapter(GetTeamRetrospectivePort):
    def __init__(self, loader: SeasonLoader):
        self.loader = loader

    async def execute(self, context: Context) -> dict:
        user_id = context.get_property("user_id", UUID)
        team_id = context.get_property("team_id", UUID)
        data = await self.loader.latest()
        if data is None or not any(m.user_id == user_id for m in data.members.get(team_id, [])):
            raise BusinessException("Retrospectiva disponível só para quem é da equipe")
        return season_stats.team(data, team_id)
