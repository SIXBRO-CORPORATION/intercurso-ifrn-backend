from uuid import UUID

from core.business.messaging.get_preferences_port import GetPreferencesPort
from core.context import Context
from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from domain.messaging.notification_preference import NotificationPreference


class GetPreferencesAdapter(GetPreferencesPort):
    def __init__(self, follow_repository: FollowRepositoryPort):
        self.follow_repository = follow_repository

    async def execute(self, context: Context) -> NotificationPreference:
        user_id = context.get_property("user_id", UUID)
        found = await self.follow_repository.find_preferences([user_id])
        return found[0] if found else NotificationPreference(user_id=user_id)
