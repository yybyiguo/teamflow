"""Rate-limiting behaviour tests."""

from __future__ import annotations

from httpx import AsyncClient
from starlette.requests import Request

from app.api.v1.auth import client_ip
from app.core import ratelimit
from app.core.ratelimit import (
    RedisSlidingWindowLimiter,
    login_account_limiter,
    login_ip_limiter,
    register_ip_limiter,
)
from tests.conftest import register_user


def build_request(headers: dict[str, str], client: tuple[str, int] | None) -> Request:
    return Request(
        {
            "type": "http",
            "headers": [(key.lower().encode(), value.encode()) for key, value in headers.items()],
            "client": client,
        }
    )


def test_client_ip_prefers_x_forwarded_for() -> None:
    request = build_request({"X-Forwarded-For": "203.0.113.10"}, ("10.0.0.1", 1234))

    assert client_ip(request) == "203.0.113.10"


def test_client_ip_takes_leftmost_forwarded_entry() -> None:
    request = build_request(
        {"X-Forwarded-For": "203.0.113.10, 10.0.0.1, 10.0.0.2"},
        ("10.0.0.1", 1234),
    )

    assert client_ip(request) == "203.0.113.10"


def test_client_ip_falls_back_to_socket_when_header_missing() -> None:
    request = build_request({}, ("10.0.0.1", 1234))

    assert client_ip(request) == "10.0.0.1"


async def test_limiter_blocks_after_limit(fake_redis) -> None:
    limiter = RedisSlidingWindowLimiter(fake_redis, limit=3, window_seconds=60, prefix="test")

    assert await limiter.allow("key") is True
    assert await limiter.allow("key") is True
    assert await limiter.allow("key") is True
    assert await limiter.allow("key") is False


async def test_limiter_tracks_keys_independently(fake_redis) -> None:
    limiter = RedisSlidingWindowLimiter(fake_redis, limit=1, window_seconds=60, prefix="test")

    assert await limiter.allow("a") is True
    assert await limiter.allow("a") is False
    assert await limiter.allow("b") is True


async def test_limiter_slides_window(fake_redis, monkeypatch) -> None:
    class FakeClock:
        now = 1000.0

        def time(self) -> float:
            return self.now

    clock = FakeClock()
    monkeypatch.setattr(ratelimit, "time", clock)

    limiter = RedisSlidingWindowLimiter(fake_redis, limit=2, window_seconds=60, prefix="test")

    assert await limiter.allow("key") is True
    assert await limiter.allow("key") is True
    assert await limiter.allow("key") is False

    clock.now += 61
    assert await limiter.allow("key") is True


async def test_limiter_fails_open_when_redis_unavailable(monkeypatch) -> None:
    class BrokenClient:
        async def eval(self, *args, **kwargs):
            from redis.exceptions import ConnectionError

            raise ConnectionError("redis down")

    limiter = RedisSlidingWindowLimiter(BrokenClient(), limit=1, window_seconds=60, prefix="test")

    assert await limiter.allow("key") is True


async def test_register_rate_limited_by_ip(client: AsyncClient, monkeypatch, fake_redis) -> None:
    monkeypatch.setattr(register_ip_limiter, "limit", 3)

    def payload(index: int) -> dict[str, str]:
        return {
            "email": f"user{index}@example.com",
            "username": f"user{index}",
            "password": "Password123",
        }

    for index in range(3):
        response = await client.post("/api/v1/auth/register", json=payload(index))
        assert response.status_code == 201

    blocked = await client.post("/api/v1/auth/register", json=payload(9))
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


async def test_login_rate_limited_by_ip(client: AsyncClient, monkeypatch, fake_redis) -> None:
    monkeypatch.setattr(login_ip_limiter, "limit", 3)

    for index in range(3):
        response = await client.post(
            "/api/v1/auth/login",
            json={"login": f"user{index}@example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401

    blocked = await client.post(
        "/api/v1/auth/login",
        json={"login": "user9@example.com", "password": "wrong-password"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


async def test_login_rate_limited_by_account(
    client: AsyncClient, monkeypatch, fake_redis
) -> None:
    await register_user(client, "login@example.com", "login")
    monkeypatch.setattr(login_account_limiter, "limit", 3)

    for _ in range(3):
        response = await client.post(
            "/api/v1/auth/login",
            json={"login": "login@example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401

    blocked = await client.post(
        "/api/v1/auth/login",
        json={"login": "login@example.com", "password": "wrong-password"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"


async def test_register_rate_limit_isolated_by_forwarded_ip(
    client: AsyncClient, monkeypatch, fake_redis
) -> None:
    monkeypatch.setattr(register_ip_limiter, "limit", 1)

    def payload(name: str) -> dict[str, str]:
        return {
            "email": f"{name}@example.com",
            "username": name,
            "password": "Password123",
        }

    first_ip = {"X-Forwarded-For": "203.0.113.10"}
    second_ip = {"X-Forwarded-For": "203.0.113.11, 10.0.0.1"}

    created = await client.post("/api/v1/auth/register", json=payload("alpha"), headers=first_ip)
    assert created.status_code == 201

    blocked = await client.post("/api/v1/auth/register", json=payload("beta"), headers=first_ip)
    assert blocked.status_code == 429

    other_ip = await client.post(
        "/api/v1/auth/register", json=payload("gamma"), headers=second_ip
    )
    assert other_ip.status_code == 201
