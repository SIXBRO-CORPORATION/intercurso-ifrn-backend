from uuid import UUID

from business.retrospective import season_stats
from business.retrospective.season_loader import SeasonLoader
from core.business.retrospective.get_badges_port import GetBadgesPort
from core.context import Context


class GetBadgesAdapter(GetBadgesPort):
    def __init__(self, loader: SeasonLoader):
        self.loader = loader

    async def execute(self, context: Context) -> dict:
        seasons = [await self.loader.load(season) for season in await self.loader.finished_seasons()]
        return season_stats.badges(seasons, context.get_property("user_id", UUID))
