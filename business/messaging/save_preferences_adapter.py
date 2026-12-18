from uuid import UUID

from core.business.messaging.save_preferences_port import SavePreferencesPort
from core.context import Context
from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from domain.messaging.notification_preference import NotificationPreference


class SavePreferencesAdapter(SavePreferencesPort):
    def __init__(self, follow_repository: FollowRepositoryPort):
        self.follow_repository = follow_repository

    async def execute(self, context: Context) -> NotificationPreference:
        user_id = context.get_property("user_id", UUID)
        found = await self.follow_repository.find_preferences([user_id])
        preference = found[0] if found else NotificationPreference(user_id=user_id)
        preference.quiet_during_class = context.get_property("quiet_during_class", bool)
        preference.team_updates = context.get_property("team_updates", bool)
        return await self.follow_repository.save_preference(preference)
