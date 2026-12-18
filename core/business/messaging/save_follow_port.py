from core.command import Command
from domain.messaging.follow import Follow


class SaveFollowPort(Command[Follow]):
    pass
