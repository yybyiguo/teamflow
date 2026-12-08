"""Project CRUD, membership and permission tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import register_user


async def _create_project(client: AsyncClient, headers: dict[str, str], name: str = "官网改版"):
    response = await client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": name, "description": "项目描述", "color": "#6366f1"},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_project_crud_and_permissions(client: AsyncClient, auth_headers) -> None:
    owner = await register_user(client, "owner@example.com", "项目 Owner")
    member = await register_user(client, "member@example.com", "项目 Member")
    outsider = await register_user(client, "outsider@example.com", "项目 Outsider")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    outsider_headers = auth_headers(outsider["access_token"])

    project = await _create_project(client, owner_headers)
    assert project["role"] == "owner"
    assert project["member_count"] == 1
    assert project["task_count"] == 0
    project_id = project["id"]

    listed = await client.get("/api/v1/projects", headers=owner_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == project_id

    outsider_list = await client.get("/api/v1/projects", headers=outsider_headers)
    assert outsider_list.json()["total"] == 0

    hidden = await client.get(f"/api/v1/projects/{project_id}", headers=outsider_headers)
    assert hidden.status_code == 404

    added = await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner_headers,
        json={"email": "member@example.com", "role": "member"},
    )
    assert added.status_code == 201, added.text
    assert added.json()["user"]["email"] == "member@example.com"

    visible = await client.get(f"/api/v1/projects/{project_id}", headers=member_headers)
    assert visible.status_code == 200
    assert len(visible.json()["members"]) == 2

    forbidden = await client.patch(
        f"/api/v1/projects/{project_id}", headers=member_headers, json={"name": "越权修改"}
    )
    assert forbidden.status_code == 403

    updated = await client.patch(
        f"/api/v1/projects/{project_id}",
        headers=owner_headers,
        json={"name": "官网 2.0", "status": "archived"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "官网 2.0"
    assert updated.json()["status"] == "archived"

    member_delete = await client.delete(f"/api/v1/projects/{project_id}", headers=member_headers)
    assert member_delete.status_code == 403

    deleted = await client.delete(f"/api/v1/projects/{project_id}", headers=owner_headers)
    assert deleted.status_code == 204

    gone = await client.get(f"/api/v1/projects/{project_id}", headers=owner_headers)
    assert gone.status_code == 404


async def test_member_management_rules(client: AsyncClient, auth_headers) -> None:
    owner = await register_user(client, "lead@example.com", "负责人")
    member = await register_user(client, "dev@example.com", "开发")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    project = await _create_project(client, owner_headers)
    project_id = project["id"]

    missing_user = await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner_headers,
        json={"email": "ghost@example.com", "role": "member"},
    )
    assert missing_user.status_code == 404

    await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner_headers,
        json={"email": "dev@example.com", "role": "member"},
    )
    duplicate = await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=owner_headers,
        json={"email": "dev@example.com", "role": "member"},
    )
    assert duplicate.status_code == 409

    member_cannot_add = await client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=member_headers,
        json={"email": "lead@example.com", "role": "member"},
    )
    assert member_cannot_add.status_code == 403

    promoted = await client.patch(
        f"/api/v1/projects/{project_id}/members/{member['user']['id']}",
        headers=owner_headers,
        json={"role": "admin"},
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "admin"

    removed = await client.delete(
        f"/api/v1/projects/{project_id}/members/{member['user']['id']}",
        headers=owner_headers,
    )
    assert removed.status_code == 204
