from uuid import UUID

from core.business.users.get_user_by_admin_port import GetUserByAdminPort
from core.context import Context
from core.persistence.user.user_repository_port import UserRepositoryPort
from domain.exceptions.not_found_exception import NotFoundException
from domain.user.user import User


class GetUserByAdminAdapter(GetUserByAdminPort):
    def __init__(self, user_repository: UserRepositoryPort):
        self.user_repository = user_repository

    async def execute(self, context: Context) -> User:
        user = await self.user_repository.get(
            context.get_property("target_user_id", UUID)
        )
        if user is None:
            raise NotFoundException("Usuário não encontrado")
        return user
