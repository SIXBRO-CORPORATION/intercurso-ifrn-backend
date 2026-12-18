from business.retrospective import season_stats
from business.retrospective.season_loader import SeasonLoader
from core.business.retrospective.get_campus_retrospective_port import GetCampusRetrospectivePort
from core.context import Context


class GetCampusRetrospectiveAdapter(GetCampusRetrospectivePort):
    def __init__(self, loader: SeasonLoader):
        self.loader = loader

    async def execute(self, context: Context) -> dict | None:
        data = await self.loader.latest()
        return season_stats.campus(data) if data else None
