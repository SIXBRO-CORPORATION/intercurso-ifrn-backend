from core.command import Command
from domain.messaging.notification_preference import NotificationPreference


class GetPreferencesPort(Command[NotificationPreference]):
    pass
