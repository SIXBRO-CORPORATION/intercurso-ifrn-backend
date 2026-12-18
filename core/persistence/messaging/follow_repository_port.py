from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from domain.enums.follow_target import FollowTarget
from domain.messaging.follow import Follow
from domain.messaging.notification_preference import NotificationPreference


class FollowRepositoryPort(ABC):
    """Seguidos e preferências de aviso: as duas tabelas do mesmo assunto."""

    @abstractmethod
    async def list_by_user(self, user_id: UUID) -> List[Follow]:
        pass

    @abstractmethod
    async def find(self, user_id: UUID, target_type: FollowTarget, target_id: UUID) -> Optional[Follow]:
        pass

    @abstractmethod
    async def find_by_targets(self, target_ids: List[UUID]) -> List[Follow]:
        pass

    @abstractmethod
    async def save(self, follow: Follow) -> Follow:
        pass

    @abstractmethod
    async def delete(self, user_id: UUID, target_type: FollowTarget, target_id: UUID) -> None:
        pass

    @abstractmethod
    async def find_preferences(self, user_ids: List[UUID]) -> List[NotificationPreference]:
        pass

    @abstractmethod
    async def save_preference(self, preference: NotificationPreference) -> NotificationPreference:
        pass
