"""In-app notification fan-out and read state."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import (
    add_project_member,
    auth_headers,
    create_project,
    register_user,
)


async def _setup(client: AsyncClient):
    owner = await register_user(client, "nt-owner@example.com", "nt-owner")
    member = await register_user(client, "nt-member@example.com", "nt-member")
    outsider = await register_user(client, "nt-out@example.com", "nt-out")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    outsider_headers = auth_headers(outsider["access_token"])
    project = await create_project(client, owner_headers, key="NOTIFY")
    await add_project_member(client, owner_headers, project["id"], "nt-member")

    response = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        json={"title": "通知任务", "assignee_id": member["user"]["id"]},
    )
    assert response.status_code == 201, response.text
    return owner_headers, member_headers, outsider_headers, project, response.json()["data"]


async def _list(client: AsyncClient, headers: dict[str, str], **params):
    response = await client.get("/api/v1/notifications", headers=headers, params=params)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def _unread(client: AsyncClient, headers: dict[str, str]) -> int:
    response = await client.get("/api/v1/notifications/unread-count", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]["count"]


async def test_notification_events_and_read_state(client: AsyncClient) -> None:
    owner_headers, member_headers, outsider_headers, _, task = await _setup(client)
    task_id = task["id"]

    assigned = await _list(client, member_headers)
    assert assigned["total"] == 1
    assert assigned["items"][0]["type"] == "assigned"
    assert "指派给你" in assigned["items"][0]["message"]
    assert assigned["items"][0]["task_id"] == task_id
    assert assigned["items"][0]["is_read"] is False
    assert await _unread(client, member_headers) == 1
    assert await _unread(client, owner_headers) == 0

    status_update = await client.patch(
        f"/api/v1/tasks/{task_id}", headers=owner_headers, json={"status": "in_progress"}
    )
    assert status_update.status_code == 200
    member_items = await _list(client, member_headers)
    assert [item["type"] for item in member_items["items"]] == [
        "status_changed",
        "assigned",
    ]
    assert await _unread(client, member_headers) == 2

    member_update = await client.patch(
        f"/api/v1/tasks/{task_id}", headers=member_headers, json={"status": "done"}
    )
    assert member_update.status_code == 200
    owner_items = await _list(client, owner_headers)
    assert [item["type"] for item in owner_items["items"]] == ["status_changed"]
    assert await _unread(client, owner_headers) == 1

    mention_comment = await client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=owner_headers,
        json={"body": "请 @nt-member 复核一下"},
    )
    assert mention_comment.status_code == 201
    member_items = await _list(client, member_headers)
    assert [item["type"] for item in member_items["items"]] == [
        "mention",
        "status_changed",
        "assigned",
    ]
    assert await _unread(client, owner_headers) == 1

    reply = await client.post(
        f"/api/v1/tasks/{task_id}/comments", headers=member_headers, json={"body": "收到"}
    )
    assert reply.status_code == 201
    owner_items = await _list(client, owner_headers)
    assert [item["type"] for item in owner_items["items"]] == [
        "comment",
        "status_changed",
    ]
    assert await _unread(client, owner_headers) == 2

    reassign = await client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=member_headers,
        json={"assignee_id": task["creator_id"]},
    )
    assert reassign.status_code == 200
    owner_after_assign = await _list(client, owner_headers)
    assert owner_after_assign["items"][0]["type"] == "assigned"
    assert await _unread(client, member_headers) == 3
    assert await _unread(client, owner_headers) == 3

    first = member_items["items"][0]
    read = await client.patch(
        f"/api/v1/notifications/{first['id']}/read", headers=member_headers
    )
    assert read.status_code == 200
    assert read.json()["data"]["is_read"] is True
    assert await _unread(client, member_headers) == 2

    foreign = await client.patch(
        f"/api/v1/notifications/{first['id']}/read", headers=owner_headers
    )
    assert foreign.status_code == 404

    outsider_read = await client.patch(
        f"/api/v1/notifications/{first['id']}/read", headers=outsider_headers
    )
    assert outsider_read.status_code == 404

    unread_only = await _list(client, member_headers, unread=True)
    assert unread_only["total"] == 2
    assert all(item["is_read"] is False for item in unread_only["items"])

    cleared = await client.post("/api/v1/notifications/read-all", headers=member_headers)
    assert cleared.status_code == 200
    assert await _unread(client, member_headers) == 0
    assert (await _list(client, member_headers, unread=True))["total"] == 0
    assert (await _list(client, member_headers))["total"] == 3
