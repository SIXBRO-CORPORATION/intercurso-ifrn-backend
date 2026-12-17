from abc import abstractmethod
from typing import List, Optional, Tuple
from uuid import UUID

from core.persistence.commons.base_repository_port import BaseRepositoryPort
from domain.enums.user_role import UserRole
from domain.user.user import User


class UserRepositoryPort(BaseRepositoryPort[User]):
    @abstractmethod
    async def search(
        self,
        role: Optional[UserRole],
        active: Optional[bool],
        atleta: Optional[bool],
        q: Optional[str],
        offset: int,
        limit: int,
    ) -> Tuple[List[User], int]:
        """Página de usuários ordenada por nome e o total sem paginação."""
        pass

    @abstractmethod
    async def find_by_email(self, email: str) -> Optional[User]:
        pass

    @abstractmethod
    async def find_by_ids(self, user_ids: List[UUID]) -> List[User]:
        pass

    @abstractmethod
    async def exists_by_email(self, email: str) -> bool:
        pass

    @abstractmethod
    async def exists_by_matricula(self, matricula: str) -> bool:
        pass

    @abstractmethod
    async def exists_by_cpf(self, cpf: str) -> bool:
        pass

    @abstractmethod
    async def find_by_matricula(self, matricula: str) -> Optional[User]:
        pass

    @abstractmethod
    async def clear_atleta(self, user_ids: List[UUID]) -> int:
        pass
