from core.command import Command
from domain.messaging.notification_preference import NotificationPreference


class SavePreferencesPort(Command[NotificationPreference]):
    pass
