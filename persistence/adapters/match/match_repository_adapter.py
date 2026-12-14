from datetime import datetime
from typing import Optional, List, Tuple
from uuid import UUID

from sqlalchemy import case, func, select, update, or_
from sqlalchemy.ext.asyncio import AsyncSession


from core.persistence.match.match_repository_port import MatchRepositoryPort
from domain.enums.match_status import MatchStatus
from domain.enums.match_type import MatchType
from domain.match.match import Match
from persistence.mappers.match.match_mapper import MatchMapper
from persistence.model.bracket.bracket_entity import BracketEntity
from persistence.model.match.match_entity import MatchEntity


class MatchRepositoryAdapter(MatchRepositoryPort):
    def __init__(self, session: AsyncSession, mapper: MatchMapper):
        self.session = session
        self.mapper = mapper

    async def get(self, entity_id: UUID) -> Optional[Match]:
        query = select(MatchEntity).where(
            MatchEntity.id == entity_id, MatchEntity.deleted_at.is_(None)
        )
        result = await self.session.execute(query)
        entity = result.scalar_one_or_none()
        return self.mapper.to_domain(entity) if entity else None

    async def lock_for_update(self, match_id: UUID) -> Optional[Match]:
        query = (
            select(MatchEntity)
            .where(MatchEntity.id == match_id, MatchEntity.deleted_at.is_(None))
            .with_for_update()
        )
        result = await self.session.execute(query)
        entity = result.scalar_one_or_none()
        return self.mapper.to_domain(entity) if entity else None

    async def save(self, match: Match) -> Match:
        entity = self.mapper.to_entity(match)
        entity = await self.session.merge(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return self.mapper.to_domain(entity)

    async def find_all(self) -> List[Match]:
        query = (
            select(MatchEntity)
            .where(MatchEntity.deleted_at.is_(None))
            .order_by(MatchEntity.scheduled_date.asc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def find_by_bracket(self, bracket_id: UUID) -> List[Match]:
        query = (
            select(MatchEntity)
            .where(
                MatchEntity.bracket_id == bracket_id,
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.scheduled_date.asc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def find_by_brackets(self, bracket_ids: List[UUID]) -> List[Match]:
        if not bracket_ids:
            return []
        query = (
            select(MatchEntity)
            .where(
                MatchEntity.bracket_id.in_(bracket_ids),
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.scheduled_date.asc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def find_by_team(self, team_id: UUID) -> List[Match]:
        query = (
            select(MatchEntity)
            .where(
                or_(
                    MatchEntity.team1_id == team_id,
                    MatchEntity.team2_id == team_id,
                ),
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.scheduled_date.desc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def find_next_match_by_team(self, team_id: UUID) -> Optional[Match]:
        status_priority = case(
            (MatchEntity.status == MatchStatus.IN_PROGRESS.value, 0),
            else_=1,
        )
        query = (
            select(MatchEntity)
            .where(
                or_(
                    MatchEntity.team1_id == team_id,
                    MatchEntity.team2_id == team_id,
                ),
                MatchEntity.status != MatchStatus.FINISHED.value,
                MatchEntity.is_bye.is_(False),
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(status_priority, MatchEntity.scheduled_date.asc().nulls_last())
            .limit(1)
        )
        result = await self.session.execute(query)
        entity = result.scalar_one_or_none()
        return self.mapper.to_domain(entity) if entity else None

    async def find_by_status(self, status: MatchStatus) -> List[Match]:
        query = (
            select(MatchEntity)
            .where(
                MatchEntity.status == status.value,
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.scheduled_date.asc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def find_in_progress_matches(self) -> List[Match]:
        query = (
            select(MatchEntity)
            .where(
                MatchEntity.status == MatchStatus.IN_PROGRESS.value,
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.started_at.desc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def find_in_progress_by_monitor(self, monitor_id: UUID) -> Optional[Match]:
        query = select(MatchEntity).where(
            MatchEntity.monitor_id == monitor_id,
            MatchEntity.status == MatchStatus.IN_PROGRESS.value,
            MatchEntity.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        entity = result.scalar_one_or_none()
        return self.mapper.to_domain(entity) if entity else None

    async def find_scheduled_by_date(
        self, start_date: datetime, end_date: datetime
    ) -> List[Match]:
        query = (
            select(MatchEntity)
            .where(
                MatchEntity.status == MatchStatus.SCHEDULED.value,
                MatchEntity.scheduled_date >= start_date,
                MatchEntity.scheduled_date <= end_date,
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.scheduled_date.asc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def exists_non_scheduled_by_bracket(self, bracket_id: UUID) -> bool:
        query = select(MatchEntity.id).where(
            MatchEntity.bracket_id == bracket_id,
            MatchEntity.status != MatchStatus.SCHEDULED.value,
            MatchEntity.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None

    async def find_by_bracket_group(self, bracket_group_id: UUID) -> List[Match]:
        query = (
            select(MatchEntity)
            .where(
                MatchEntity.bracket_group_id == bracket_group_id,
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.scheduled_date.asc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def delete_by_bracket(self, bracket_id: UUID) -> int:
        query = (
            update(MatchEntity)
            .where(
                MatchEntity.bracket_id == bracket_id,
                MatchEntity.deleted_at.is_(None),
            )
            .values(deleted_at=datetime.now(), modified_at=datetime.now())
        )
        result = await self.session.execute(query)
        await self.session.flush()
        return result.rowcount

    async def delete(self, match_id: UUID) -> int:
        query = (
            update(MatchEntity)
            .where(
                MatchEntity.id == match_id,
                MatchEntity.deleted_at.is_(None),
            )
            .values(deleted_at=datetime.now(), modified_at=datetime.now())
        )
        result = await self.session.execute(query)
        await self.session.flush()
        return result.rowcount

    async def find_by_bracket_and_type(
        self, bracket_id: UUID, match_type: MatchType
    ) -> Optional[Match]:
        query = select(MatchEntity).where(
            MatchEntity.bracket_id == bracket_id,
            MatchEntity.match_type == match_type.value,
            MatchEntity.deleted_at.is_(None),
        )
        result = await self.session.execute(query)
        entity = result.scalar_one_or_none()
        return self.mapper.to_domain(entity) if entity else None

    async def find_unfinished_by_season(self, season_id: UUID) -> List[Match]:
        query = (
            select(MatchEntity)
            .join(BracketEntity, MatchEntity.bracket_id == BracketEntity.id)
            .where(
                BracketEntity.season_id == season_id,
                BracketEntity.deleted_at.is_(None),
                MatchEntity.status != MatchStatus.FINISHED.value,
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.scheduled_date.asc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def find_tbd_matches_by_bracket(self, bracket_id: UUID) -> List[Match]:
        query = (
            select(MatchEntity)
            .where(
                MatchEntity.bracket_id == bracket_id,
                or_(
                    MatchEntity.team1_id.is_(None),
                    MatchEntity.team2_id.is_(None),
                ),
                MatchEntity.deleted_at.is_(None),
            )
            .order_by(MatchEntity.scheduled_date.asc())
        )
        result = await self.session.execute(query)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def search_by_season(
        self,
        season_id: UUID,
        modality_id: Optional[UUID],
        status: Optional[MatchStatus],
        date_from: Optional[datetime],
        date_to: Optional[datetime],
        offset: int,
        limit: int,
        match_type: Optional[MatchType] = None,
    ) -> Tuple[List[Match], int]:
        filters = [
            BracketEntity.season_id == season_id,
            BracketEntity.deleted_at.is_(None),
            MatchEntity.deleted_at.is_(None),
            MatchEntity.is_bye.is_(False),
        ]
        if modality_id is not None:
            filters.append(BracketEntity.modality_id == modality_id)
        if status is not None:
            filters.append(MatchEntity.status == status.value)
        if match_type is not None:
            filters.append(MatchEntity.match_type == match_type.value)
        if date_from is not None:
            filters.append(MatchEntity.scheduled_date >= date_from)
        if date_to is not None:
            filters.append(MatchEntity.scheduled_date <= date_to)

        join = MatchEntity.bracket_id == BracketEntity.id
        total = await self.session.scalar(
            select(func.count(MatchEntity.id)).join(BracketEntity, join).where(*filters)
        )
        query = (
            select(MatchEntity)
            .join(BracketEntity, join)
            .where(*filters)
            .order_by(MatchEntity.scheduled_date.asc().nulls_last(), MatchEntity.id)
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return [self.mapper.to_domain(e) for e in result.scalars().all()], total or 0

    async def insert_all(self, models: List[Match]) -> List[Match]:
        entities = [self.mapper.to_entity(model) for model in models]
        self.session.add_all(entities)
        await self.session.flush()
        return [self.mapper.to_domain(entity) for entity in entities]
