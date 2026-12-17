from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from business.users.get_user_by_admin_adapter import GetUserByAdminAdapter
from business.users.list_users_adapter import ListUsersAdapter
from core.context import Context
from domain.enums.user_role import UserRole
from domain.exceptions.not_found_exception import NotFoundException
from domain.user.user import User


def context(**properties):
    ctx = Context()
    for key, value in properties.items():
        ctx.put_property(key, value)
    return ctx


@pytest.mark.unit
class TestListUsersAdapter:
    async def test_pages_and_forwards_filters(self):
        repository = AsyncMock()
        repository.search.return_value = (["u"], 41)
        ctx = context(
            role=UserRole.MONITOR,
            active=False,
            atleta=True,
            q="  ana  ",
            page=3,
            size=10,
        )

        assert await ListUsersAdapter(repository).execute(ctx) == ["u"]

        repository.search.assert_awaited_once_with(
            UserRole.MONITOR, False, True, "ana", 20, 10
        )
        assert ctx.get("total") == 41

    async def test_blank_search_and_no_filters(self):
        repository = AsyncMock()
        repository.search.return_value = ([], 0)

        await ListUsersAdapter(repository).execute(context(q="   ", page=1, size=20))

        repository.search.assert_awaited_once_with(None, None, None, None, 0, 20)


@pytest.mark.unit
class TestGetUserByAdminAdapter:
    async def test_returns_the_user(self):
        repository = AsyncMock()
        user = User(id=uuid4(), name="Ana")
        repository.get.return_value = user

        assert (
            await GetUserByAdminAdapter(repository).execute(
                context(target_user_id=user.id)
            )
            is user
        )

    async def test_unknown_user_is_not_found(self):
        repository = AsyncMock()
        repository.get.return_value = None

        with pytest.raises(NotFoundException, match="Usuário não encontrado"):
            await GetUserByAdminAdapter(repository).execute(
                context(target_user_id=uuid4())
            )
