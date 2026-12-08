"""Authentication, refresh-token rotation and password-change tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import auth_headers, register_user


async def test_register_login_refresh_and_logout(client: AsyncClient) -> None:
    data = await register_user(client, "ada@example.com", "ada")
    assert data["user"]["username"] == "ada"
    assert data["user"]["bio"] is None
    assert data["access_token"] and data["refresh_token"]

    me = await client.get("/api/v1/users/me", headers=auth_headers(data["access_token"]))
    assert me.status_code == 200
    assert me.json()["data"]["email"] == "ada@example.com"

    by_email = await client.post(
        "/api/v1/auth/login",
        json={"login": "ADA@example.com", "password": "Password123"},
    )
    assert by_email.status_code == 200
    assert by_email.json()["data"]["user"]["id"] == data["user"]["id"]

    by_username = await client.post(
        "/api/v1/auth/login",
        json={"login": "ada", "password": "Password123"},
    )
    assert by_username.status_code == 200

    refreshed = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": data["refresh_token"]}
    )
    assert refreshed.status_code == 200
    new_pair = refreshed.json()["data"]
    assert set(new_pair) == {"access_token", "refresh_token"}
    assert new_pair["refresh_token"] != data["refresh_token"]

    reused = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": data["refresh_token"]}
    )
    assert reused.status_code == 401
    assert reused.json()["error"]["code"] == "UNAUTHORIZED"

    logout = await client.post(
        "/api/v1/auth/logout",
        headers=auth_headers(new_pair["access_token"]),
        json={"refresh_token": new_pair["refresh_token"]},
    )
    assert logout.status_code == 204

    after_logout = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": new_pair["refresh_token"]}
    )
    assert after_logout.status_code == 401


async def test_duplicate_identity_and_invalid_credentials(client: AsyncClient) -> None:
    await register_user(client, "grace@example.com", "grace")

    duplicate_email = await client.post(
        "/api/v1/auth/register",
        json={"email": "GRACE@example.com", "username": "grace2", "password": "Password123"},
    )
    assert duplicate_email.status_code == 409
    assert duplicate_email.json()["error"]["code"] == "CONFLICT"

    duplicate_username = await client.post(
        "/api/v1/auth/register",
        json={"email": "grace2@example.com", "username": "grace", "password": "Password123"},
    )
    assert duplicate_username.status_code == 409

    wrong_password = await client.post(
        "/api/v1/auth/login",
        json={"login": "grace@example.com", "password": "not-the-password"},
    )
    assert wrong_password.status_code == 401
    assert wrong_password.json()["error"]["code"] == "INVALID_CREDENTIALS"

    unknown = await client.post(
        "/api/v1/auth/login",
        json={"login": "nobody@example.com", "password": "Password123"},
    )
    assert unknown.status_code == 401


async def test_validation_and_unauthenticated_requests(client: AsyncClient) -> None:
    weak_password = await client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "username": "weak", "password": "abcdefgh"},
    )
    assert weak_password.status_code == 400
    body = weak_password.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"]

    anonymous = await client.get("/api/v1/projects")
    assert anonymous.status_code == 401
    assert anonymous.json()["error"]["code"] == "UNAUTHORIZED"

    bad_token = await client.get(
        "/api/v1/users/me", headers={"Authorization": "Bearer not-a-token"}
    )
    assert bad_token.status_code == 401


async def test_password_change_revokes_sessions(client: AsyncClient) -> None:
    data = await register_user(client, "hopper@example.com", "hopper")
    headers = auth_headers(data["access_token"])

    wrong_old = await client.post(
        "/api/v1/users/me/password",
        headers=headers,
        json={"old_password": "WrongPass123", "new_password": "NewPass456"},
    )
    assert wrong_old.status_code == 400

    changed = await client.post(
        "/api/v1/users/me/password",
        headers=headers,
        json={"old_password": "Password123", "new_password": "NewPass456"},
    )
    assert changed.status_code == 204

    old_access = await client.get("/api/v1/users/me", headers=headers)
    assert old_access.status_code == 401

    old_refresh = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": data["refresh_token"]}
    )
    assert old_refresh.status_code == 401

    old_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "hopper", "password": "Password123"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        json={"login": "hopper", "password": "NewPass456"},
    )
    assert new_login.status_code == 200


async def test_profile_update(client: AsyncClient) -> None:
    first = await register_user(client, "first@example.com", "first")
    second = await register_user(client, "second@example.com", "second")
    headers = auth_headers(first["access_token"])

    updated = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"username": "new-name", "bio": "hello", "avatar_url": "https://example.com/a.png"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["username"] == "new-name"

    conflict = await client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"username": second["user"]["username"]},
    )
    assert conflict.status_code == 409
