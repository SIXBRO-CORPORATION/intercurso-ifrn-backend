"""GET /api/user/ e /api/user/{id}: busca em SQLite em memória + controle de acesso."""

from uuid import uuid4

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.ext.compiler import compiles

from domain.enums.user_role import UserRole
from domain.user.user import User
from persistence.adapters.user.user_repository_adapter import UserRepositoryAdapter
from persistence.mappers.user.user_mapper import UserMapper
from persistence.model.abstract_entity import Base
from persistence.model.user.user_entity import UserEntity
from web.dependencies import get_current_user, get_user_repository
from web.main import app


@compiles(JSONB, "sqlite")
def _jsonb_for_sqlite(type_, compiler, **kw):
    return "JSON"


def user(name, **kw):
    n = uuid4().int
    values = dict(
        id=uuid4(),
        name=name,
        cpf=str(n)[:11],
        matricula=str(n)[-14:],
        role="USER",
        atleta=False,
        active=True,
    )
    values.update(kw)
    return UserEntity(**values)


@pytest_asyncio.fixture
async def repository():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(
            lambda c: Base.metadata.create_all(c, tables=[UserEntity.__table__])
        )
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        session.add_all(
            [
                user(
                    "Carla Dias",
                    email="carla@ifrn.edu.br",
                    matricula="20231011",
                    role="MONITOR",
                ),
                user("Ana Lima", atleta=True),
                user("Bruno_Reis", active=False),
                user("Bruno Silva"),
            ]
        )
        await session.flush()
        yield UserRepositoryAdapter(session, UserMapper())
    await engine.dispose()


async def get(repository, as_role, url, **params):
    app.dependency_overrides[get_user_repository] = lambda: repository
    if as_role:
        app.dependency_overrides[get_current_user] = lambda: User(
            id=uuid4(), role=as_role, active=True
        )
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://t"
        ) as client:
            return await client.get(url, params=params)
    finally:
        app.dependency_overrides.pop(get_user_repository, None)
        app.dependency_overrides.pop(get_current_user, None)


async def names(repository, **params):
    response = await get(repository, UserRole.ADMIN, "/api/user/", **params)
    assert response.status_code == 200, response.text
    return [item["name"] for item in response.json()["data"]["items"]]


class TestListUsers:
    async def test_orders_by_name_and_paginates_with_total(self, repository):
        response = await get(repository, UserRole.ADMIN, "/api/user/", page=2, size=3)
        data = response.json()["data"]

        assert [i["name"] for i in data["items"]] == ["Carla Dias"]
        assert (data["total"], data["page"], data["size"]) == (4, 2, 3)
        assert "cpf" not in response.text

    async def test_searches_name_email_and_matricula(self, repository):
        assert await names(repository, q="bruno") == ["Bruno Silva", "Bruno_Reis"]
        assert await names(repository, q="CARLA@ifrn") == ["Carla Dias"]
        assert await names(repository, q="231011") == ["Carla Dias"]

    async def test_wildcards_are_literal(self, repository):
        assert await names(repository, q="_") == ["Bruno_Reis"]
        assert await names(repository, q="%") == []

    async def test_filters_combine(self, repository):
        assert await names(repository, role="MONITOR") == ["Carla Dias"]
        assert await names(repository, atleta="true") == ["Ana Lima"]
        assert await names(repository, active="false", q="bruno") == ["Bruno_Reis"]
        assert await names(repository, role="MONITOR", active="false") == []

    async def test_total_counts_only_the_filtered_users(self, repository):
        response = await get(repository, UserRole.ADMIN, "/api/user/", q="bruno", size=1)
        assert response.json()["data"]["total"] == 2

    async def test_rejects_invalid_params(self, repository):
        for params in ({"size": 101}, {"page": 0}, {"page": 10**18}, {"role": "OUTRO"}):
            response = await get(repository, UserRole.ADMIN, "/api/user/", **params)
            assert response.status_code == 422, params


class TestGetUser:
    async def test_returns_detail_or_404(self, repository):
        (found,) = await repository.find_by_ids(
            [(await repository.find_by_matricula("20231011")).id]
        )

        ok = await get(repository, UserRole.ADMIN, f"/api/user/{found.id}")
        missing = await get(repository, UserRole.ADMIN, f"/api/user/{uuid4()}")

        assert ok.json()["data"]["email"] == "carla@ifrn.edu.br"
        assert missing.status_code == 404
        assert missing.json()["error"] == "Usuário não encontrado"


class TestAccess:
    async def test_only_admin(self, repository):
        for url in ("/api/user/", f"/api/user/{uuid4()}"):
            assert (await get(repository, None, url)).status_code in (401, 403)
            for role in (UserRole.USER, UserRole.MONITOR):
                assert (await get(repository, role, url)).status_code == 403, (
                    url,
                    role,
                )
