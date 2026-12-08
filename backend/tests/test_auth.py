"""Authentication and session lifecycle tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import register_user


async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


async def test_register_login_me_and_refresh(client: AsyncClient, auth_headers) -> None:
    payload = await register_user(client, "ada@example.com", "Ada Lovelace")
    assert payload["user"]["email"] == "ada@example.com"
    assert payload["token_type"] == "bearer"
    assert payload["access_token"]

    me = await client.get("/api/v1/auth/me", headers=auth_headers(payload["access_token"]))
    assert me.status_code == 200
    assert me.json()["full_name"] == "Ada Lovelace"

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "ADA@example.com", "password": "Password123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == payload["user"]["id"]

    refreshed = await client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]


async def test_duplicate_email_and_bad_credentials(client: AsyncClient) -> None:
    await register_user(client, "grace@example.com", "Grace Hopper")

    duplicate = await client.post(
        "/api/v1/auth/register",
        json={"email": "GRACE@example.com", "full_name": "Grace", "password": "Password123"},
    )
    assert duplicate.status_code == 409

    wrong_password = await client.post(
        "/api/v1/auth/login",
        json={"email": "grace@example.com", "password": "not-the-password"},
    )
    assert wrong_password.status_code == 401

    unknown_user = await client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Password123"},
    )
    assert unknown_user.status_code == 401


async def test_validation_and_unauthenticated_access(client: AsyncClient) -> None:
    short_password = await client.post(
        "/api/v1/auth/register",
        json={"email": "bad@example.com", "full_name": "Bad", "password": "123"},
    )
    assert short_password.status_code == 422
    assert short_password.json()["code"] == "validation_error"

    anonymous = await client.get("/api/v1/projects")
    assert anonymous.status_code == 401


async def test_logout_clears_refresh_cookie(client: AsyncClient) -> None:
    await register_user(client, "logout@example.com")
    logout = await client.post("/api/v1/auth/logout")
    assert logout.status_code == 204

    refreshed = await client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 401
