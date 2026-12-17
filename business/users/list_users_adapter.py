from typing import List

from core.business.users.list_users_port import ListUsersPort
from core.context import Context
from core.persistence.user.user_repository_port import UserRepositoryPort
from domain.enums.user_role import UserRole
from domain.user.user import User


class ListUsersAdapter(ListUsersPort):
    def __init__(self, user_repository: UserRepositoryPort):
        self.user_repository = user_repository

    async def execute(self, context: Context) -> List[User]:
        size = context.get_property("size", int)
        users, total = await self.user_repository.search(
            context.get_property("role", UserRole),
            context.get_property("active", bool),
            context.get_property("atleta", bool),
            (context.get_property("q", str) or "").strip() or None,
            (context.get_property("page", int) - 1) * size,
            size,
        )
        context.put_property("total", total)
        return users
