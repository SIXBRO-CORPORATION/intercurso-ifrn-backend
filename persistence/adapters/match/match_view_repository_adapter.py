from typing import List, Tuple
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from core.persistence.match.match_view_repository_port import MatchViewRepositoryPort
from persistence.model.match.match_view_entity import MatchViewEntity


class MatchViewRepositoryAdapter(MatchViewRepositoryPort):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, user_id: UUID, match_ids: List[UUID]) -> None:
        if not match_ids:
            return
        rows = [{"user_id": user_id, "match_id": match_id} for match_id in match_ids]
        await self.session.execute(insert(MatchViewEntity).values(rows).on_conflict_do_nothing())
        await self.session.flush()

    async def find_by_matches(self, match_ids: List[UUID]) -> List[Tuple[UUID, UUID]]:
        if not match_ids:
            return []
        result = await self.session.execute(
            select(MatchViewEntity.user_id, MatchViewEntity.match_id).where(MatchViewEntity.match_id.in_(match_ids))
        )
        return [(row.user_id, row.match_id) for row in result.all()]
