from uuid import UUID

from business.retrospective import season_stats
from business.retrospective.season_loader import SeasonLoader
from core.business.retrospective.get_my_retrospective_port import GetMyRetrospectivePort
from core.context import Context


class GetMyRetrospectiveAdapter(GetMyRetrospectivePort):
    def __init__(self, loader: SeasonLoader):
        self.loader = loader

    async def execute(self, context: Context) -> dict | None:
        data = await self.loader.latest()
        return season_stats.me(data, context.get_property("user_id", UUID)) if data else None
