from typing import List

from core.command import Command
from domain.user.user import User


class ListUsersPort(Command[List[User]]):
    pass
