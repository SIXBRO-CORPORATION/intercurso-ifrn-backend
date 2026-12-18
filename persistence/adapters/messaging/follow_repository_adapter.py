from typing import List, Optional
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from domain.enums.follow_target import FollowTarget
from domain.messaging.follow import Follow
from domain.messaging.notification_preference import NotificationPreference
from persistence.mappers.messaging.follow_mapper import FollowMapper
from persistence.model.messaging.follow_entity import FollowEntity
from persistence.model.messaging.notification_preference_entity import NotificationPreferenceEntity


class FollowRepositoryAdapter(FollowRepositoryPort):
    def __init__(self, session: AsyncSession, mapper: FollowMapper):
        self.session = session
        self.mapper = mapper

    async def _follows(self, *filters) -> List[Follow]:
        result = await self.session.execute(select(FollowEntity).where(*filters))
        return [self.mapper.to_domain(entity) for entity in result.scalars().all()]

    async def list_by_user(self, user_id: UUID) -> List[Follow]:
        return await self._follows(FollowEntity.user_id == user_id)

    async def find(self, user_id: UUID, target_type: FollowTarget, target_id: UUID) -> Optional[Follow]:
        found = await self._follows(
            FollowEntity.user_id == user_id,
            FollowEntity.target_type == target_type.value,
            FollowEntity.target_id == target_id,
        )
        return found[0] if found else None

    async def find_by_targets(self, target_ids: List[UUID]) -> List[Follow]:
        return await self._follows(FollowEntity.target_id.in_(target_ids))

    async def save(self, follow: Follow) -> Follow:
        entity = await self.session.merge(self.mapper.to_entity(follow))
        await self.session.flush()
        await self.session.refresh(entity)
        return self.mapper.to_domain(entity)

    async def delete(self, user_id: UUID, target_type: FollowTarget, target_id: UUID) -> None:
        await self.session.execute(
            delete(FollowEntity).where(
                FollowEntity.user_id == user_id,
                FollowEntity.target_type == target_type.value,
                FollowEntity.target_id == target_id,
            )
        )
        await self.session.flush()

    async def find_preferences(self, user_ids: List[UUID]) -> List[NotificationPreference]:
        result = await self.session.execute(
            select(NotificationPreferenceEntity).where(NotificationPreferenceEntity.user_id.in_(user_ids))
        )
        return [self.mapper.preference_to_domain(entity) for entity in result.scalars().all()]

    async def save_preference(self, preference: NotificationPreference) -> NotificationPreference:
        entity = await self.session.merge(self.mapper.preference_to_entity(preference))
        await self.session.flush()
        await self.session.refresh(entity)
        return self.mapper.preference_to_domain(entity)
