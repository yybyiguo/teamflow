"""Project CRUD, archive and membership tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import (
    add_project_member,
    auth_headers,
    create_project,
    register_user,
)


async def test_project_lifecycle_and_key(client: AsyncClient) -> None:
    owner = await register_user(client, "owner@example.com", "owner")
    headers = auth_headers(owner["access_token"])

    project = await create_project(client, headers, key="WEB-REDESIGN", name="官网改版")
    assert project["key"] == "WEB-REDESIGN"
    assert project["owner_id"] == owner["user"]["id"]
    assert project["member_count"] == 1
    assert project["task_count"] == 0
    assert project["done_task_count"] == 0

    lowercase_key = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "小写 key", "key": "lower-key"},
    )
    assert lowercase_key.status_code == 400

    duplicate = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "另一个项目", "key": "WEB-REDESIGN"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "CONFLICT"

    invalid_key = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "非法 key", "key": "lower!"},
    )
    assert invalid_key.status_code == 400

    listed = await client.get("/api/v1/projects", headers=headers)
    assert listed.status_code == 200
    page = listed.json()["data"]
    assert page["total"] == 1
    assert page["items"][0]["id"] == project["id"]

    fetched = await client.get(f"/api/v1/projects/{project['id']}", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["data"]["key"] == "WEB-REDESIGN"


async def test_project_permissions_archive_and_filter(client: AsyncClient) -> None:
    owner = await register_user(client, "lead@example.com", "lead")
    member = await register_user(client, "dev@example.com", "dev")
    outsider = await register_user(client, "out@example.com", "out")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    outsider_headers = auth_headers(outsider["access_token"])
    project = await create_project(client, owner_headers)
    await add_project_member(client, owner_headers, project["id"], "dev")

    outsider_read = await client.get(
        f"/api/v1/projects/{project['id']}", headers=outsider_headers
    )
    assert outsider_read.status_code == 403
    assert outsider_read.json()["error"]["code"] == "FORBIDDEN"

    missing = await client.get("/api/v1/projects/99999", headers=owner_headers)
    assert missing.status_code == 404

    outsider_list = await client.get("/api/v1/projects", headers=outsider_headers)
    assert outsider_list.json()["data"]["total"] == 0

    member_update = await client.patch(
        f"/api/v1/projects/{project['id']}",
        headers=member_headers,
        json={"name": "越权修改"},
    )
    assert member_update.status_code == 403

    updated = await client.patch(
        f"/api/v1/projects/{project['id']}",
        headers=owner_headers,
        json={"name": "官网改版 2.0", "description": "新描述"},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["name"] == "官网改版 2.0"

    archived = await client.post(
        f"/api/v1/projects/{project['id']}/archive", headers=owner_headers
    )
    assert archived.status_code == 200
    assert archived.json()["data"]["status"] == "archived"

    archived_list = await client.get(
        "/api/v1/projects", headers=owner_headers, params={"status": "archived"}
    )
    assert archived_list.json()["data"]["total"] == 1

    restored = await client.post(
        f"/api/v1/projects/{project['id']}/unarchive", headers=owner_headers
    )
    assert restored.status_code == 200
    assert restored.json()["data"]["status"] == "active"

    member_archive = await client.post(
        f"/api/v1/projects/{project['id']}/archive", headers=member_headers
    )
    assert member_archive.status_code == 403


async def test_member_management(client: AsyncClient) -> None:
    owner = await register_user(client, "owner2@example.com", "owner2")
    member = await register_user(client, "member2@example.com", "member2")
    by_email = await register_user(client, "email2@example.com", "email2")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    project = await create_project(client, owner_headers, key="MEMBERS")

    added = await add_project_member(client, owner_headers, project["id"], "member2")
    assert added["user_id"] == member["user"]["id"]
    assert added["role"] == "member"
    assert added["email"] == "member2@example.com"

    added_by_email = await client.post(
        f"/api/v1/projects/{project['id']}/members",
        headers=owner_headers,
        json={"email": "email2@example.com"},
    )
    assert added_by_email.status_code == 201
    assert added_by_email.json()["data"]["user_id"] == by_email["user"]["id"]

    duplicate = await client.post(
        f"/api/v1/projects/{project['id']}/members",
        headers=owner_headers,
        json={"username": "member2"},
    )
    assert duplicate.status_code == 409

    member_add = await client.post(
        f"/api/v1/projects/{project['id']}/members",
        headers=member_headers,
        json={"username": "owner2"},
    )
    assert member_add.status_code == 403

    members = await client.get(
        f"/api/v1/projects/{project['id']}/members", headers=member_headers
    )
    assert members.status_code == 200
    assert len(members.json()["data"]) == 3
    assert members.json()["data"][0]["role"] == "owner"

    remove_owner = await client.delete(
        f"/api/v1/projects/{project['id']}/members/{owner['user']['id']}",
        headers=owner_headers,
    )
    assert remove_owner.status_code == 403

    removed = await client.delete(
        f"/api/v1/projects/{project['id']}/members/{member['user']['id']}",
        headers=owner_headers,
    )
    assert removed.status_code == 204

    removed_access = await client.get(
        f"/api/v1/projects/{project['id']}", headers=member_headers
    )
    assert removed_access.status_code == 403
