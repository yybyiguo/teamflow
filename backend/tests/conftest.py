"""Test fixtures: isolated in-memory database and an async HTTP client."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest_asyncio
from fakeredis import FakeAsyncRedis
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.ratelimit import (
    login_account_limiter,
    login_ip_limiter,
    register_ip_limiter,
)
from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def fake_redis(monkeypatch) -> AsyncIterator[FakeAsyncRedis]:
    """每个用例独立一个内存 Redis，避免限流计数互相污染。"""
    fake = FakeAsyncRedis()
    for limiter in (login_ip_limiter, login_account_limiter, register_ip_limiter):
        monkeypatch.setattr(limiter, "client", fake)
    yield fake
    await fake.aclose()


@pytest_asyncio.fixture
async def test_engine():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record) -> None:  # type: ignore[no-untyped-def]
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def client(test_engine) -> AsyncIterator[AsyncClient]:
    session_factory = async_sessionmaker(
        bind=test_engine, class_=AsyncSession, expire_on_commit=False
    )

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as test_client:
        yield test_client
    app.dependency_overrides.clear()


async def register_user(
    client: AsyncClient,
    email: str,
    username: str,
    password: str = "Password123",
) -> dict:
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": password},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def auth_headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


async def create_project(
    client: AsyncClient,
    headers: dict[str, str],
    key: str = "TEAMFLOW",
    name: str = "测试项目",
) -> dict:
    response = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": name, "key": key, "description": "项目描述"},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def add_project_member(
    client: AsyncClient,
    headers: dict[str, str],
    project_id: int,
    username: str,
) -> dict:
    response = await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=headers,
        json={"username": username},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]
