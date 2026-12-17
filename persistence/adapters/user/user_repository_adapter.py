from typing import Optional, List, Tuple
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.persistence.commons.read_repository_port import T
from core.persistence.user.user_repository_port import UserRepositoryPort
from domain.enums.user_role import UserRole
from domain.user.user import User
from persistence.mappers.user.user_mapper import UserMapper
from persistence.model.user.user_entity import UserEntity


class UserRepositoryAdapter(UserRepositoryPort):
    def __init__(self, session: AsyncSession, mapper: UserMapper):
        self.session = session
        self.mapper = mapper

    async def get(self, user_id: UUID) -> Optional[User]:
        selecionar = select(UserEntity).where(UserEntity.id == user_id)
        result = await self.session.execute(selecionar)
        entity = result.scalar_one_or_none()
        return self.mapper.to_domain(entity) if entity else None

    async def save(self, user: User) -> User:
        entity = self.mapper.to_entity(user)
        entity = await self.session.merge(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return self.mapper.to_domain(entity)

    async def search(
        self,
        role: Optional[UserRole],
        active: Optional[bool],
        atleta: Optional[bool],
        q: Optional[str],
        offset: int,
        limit: int,
    ) -> Tuple[List[User], int]:
        filters = []
        if role is not None:
            filters.append(UserEntity.role == role.value)
        if active is not None:
            filters.append(UserEntity.active.is_(active))
        if atleta is not None:
            filters.append(UserEntity.atleta.is_(atleta))
        if q:
            # autoescape: `%` e `_` digitados são texto, não curinga.
            filters.append(
                or_(
                    *(
                        column.icontains(q, autoescape=True)
                        for column in (UserEntity.name, UserEntity.email, UserEntity.matricula)
                    )
                )
            )
        total = await self.session.scalar(
            select(func.count()).select_from(UserEntity).where(*filters)
        )
        result = await self.session.execute(
            select(UserEntity)
            .where(*filters)
            .order_by(UserEntity.name, UserEntity.id)
            .offset(offset)
            .limit(limit)
        )
        return [self.mapper.to_domain(entity) for entity in result.scalars().all()], total

    async def find_by_email(self, email: str) -> Optional[User]:
        selecionar = select(UserEntity).where(UserEntity.email == email)
        result = await self.session.execute(selecionar)
        entity = result.scalar_one_or_none()
        return self.mapper.to_domain(entity) if entity else None

    async def exists_by_email(self, email: str) -> bool:
        selecionar = select(UserEntity.id).where(UserEntity.email == email)
        result = await self.session.execute(selecionar)
        return result.scalar_one_or_none() is not None

    async def exists_by_matricula(self, matricula: str) -> bool:
        selecionar = select(UserEntity.id).where(
            UserEntity.matricula == str(matricula)
        )
        result = await self.session.execute(selecionar)
        return result.scalar_one_or_none() is not None

    async def exists_by_cpf(self, cpf: str) -> bool:
        selecionar = select(UserEntity.id).where(UserEntity.cpf == str(cpf))
        result = await self.session.execute(selecionar)
        return result.scalar_one_or_none() is not None

    async def find_by_ids(self, user_ids: List[UUID]) -> List[User]:
        if not user_ids:
            return []
        selecionar = select(UserEntity).where(UserEntity.id.in_(user_ids))
        result = await self.session.execute(selecionar)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def find_by_matricula(self, matricula: str) -> Optional[User]:
        selecionar = select(UserEntity).where(
            UserEntity.matricula == str(matricula)
        )
        result = await self.session.execute(selecionar)
        entity = result.scalar_one_or_none()
        return self.mapper.to_domain(entity) if entity else None

    async def find_all(self) -> List[T]:
        selecionar = select(UserEntity)
        result = await self.session.execute(selecionar)
        entities = result.scalars().all()
        return [self.mapper.to_domain(entity) for entity in entities]

    async def clear_atleta(self, user_ids: List[UUID]) -> int:
        if not user_ids:
            return 0
        query = (
            update(UserEntity)
            .where(UserEntity.id.in_(user_ids), UserEntity.atleta.is_(True))
            .values(atleta=False)
        )
        result = await self.session.execute(query)
        await self.session.flush()
        return result.rowcount
