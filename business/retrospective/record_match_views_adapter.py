from uuid import UUID

from core.business.retrospective.record_match_views_port import RecordMatchViewsPort
from core.context import Context
from core.persistence.match.match_repository_port import MatchRepositoryPort
from core.persistence.match.match_view_repository_port import MatchViewRepositoryPort
from domain.enums.match_status import MatchStatus


class RecordMatchViewsAdapter(RecordMatchViewsPort):
    def __init__(self, match_repository: MatchRepositoryPort, match_view_repository: MatchViewRepositoryPort):
        self.matches = match_repository
        self.views = match_view_repository

    async def execute(self, context: Context) -> bool:
        user_id = context.get_property("user_id", UUID)
        seen = []
        for match_id in dict.fromkeys(context.get_property("match_ids", list)):
            match = await self.matches.get(match_id)
            # Só ao vivo: aceitar jogo encerrado deixaria declarar o que não se viu.
            if match is not None and match.status == MatchStatus.IN_PROGRESS:
                seen.append(match_id)
        await self.views.add(user_id, seen)
        return True
