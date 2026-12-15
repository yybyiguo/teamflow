"""Task comments, @mention resolution and the activity trail."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import (
    add_project_member,
    auth_headers,
    create_project,
    register_user,
)


async def _setup(client: AsyncClient):
    owner = await register_user(client, "cm-owner@example.com", "cm-owner")
    member = await register_user(client, "cm-member@example.com", "cm-member")
    outsider = await register_user(client, "cm-out@example.com", "cm-out")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    outsider_headers = auth_headers(outsider["access_token"])
    project = await create_project(client, owner_headers, key="CMTS")
    await add_project_member(client, owner_headers, project["id"], "cm-member")

    response = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        json={"title": "评论任务"},
    )
    assert response.status_code == 201, response.text
    return owner_headers, member_headers, outsider_headers, project, response.json()["data"]


async def _post_comment(
    client: AsyncClient, headers: dict[str, str], task_id: int, body: str
):
    return await client.post(
        f"/api/v1/tasks/{task_id}/comments", headers=headers, json={"body": body}
    )


async def test_comment_mentions_and_permissions(client: AsyncClient) -> None:
    owner_headers, member_headers, outsider_headers, _, task = await _setup(client)
    task_id = task["id"]

    created = await _post_comment(
        client,
        member_headers,
        task_id,
        "  请 @cm-owner 跟进，@cm-out 与 @ghost 不在项目内  ",
    )
    assert created.status_code == 201, created.text
    comment = created.json()["data"]
    assert comment["body"] == "请 @cm-owner 跟进，@cm-out 与 @ghost 不在项目内"
    assert comment["author"]["username"] == "cm-member"
    assert [user["username"] for user in comment["mentions"]] == ["cm-owner"]

    duplicate_mention = await _post_comment(
        client, owner_headers, task_id, "@cm-member 收到 @cm-member"
    )
    assert [user["username"] for user in duplicate_mention.json()["data"]["mentions"]] == [
        "cm-member"
    ]

    blank = await _post_comment(client, member_headers, task_id, "   ")
    assert blank.status_code == 400
    assert blank.json()["error"]["code"] == "VALIDATION_ERROR"

    listed = await client.get(f"/api/v1/tasks/{task_id}/comments", headers=member_headers)
    assert listed.status_code == 200
    payload = listed.json()["data"]
    assert payload["total"] == 2
    assert [item["id"] for item in payload["items"]] == [
        comment["id"],
        duplicate_mention.json()["data"]["id"],
    ]

    outsider_list = await client.get(
        f"/api/v1/tasks/{task_id}/comments", headers=outsider_headers
    )
    assert outsider_list.status_code == 403
    outsider_comment = await _post_comment(client, outsider_headers, task_id, "越权评论")
    assert outsider_comment.status_code == 403

    other_member_delete = await client.delete(
        f"/api/v1/comments/{comment['id']}", headers=owner_headers
    )
    assert other_member_delete.status_code == 204

    own = await _post_comment(client, owner_headers, task_id, "作者自己删除")
    own_delete = await client.delete(
        f"/api/v1/comments/{own.json()['data']['id']}", headers=owner_headers
    )
    assert own_delete.status_code == 204

    kept = await _post_comment(client, owner_headers, task_id, "成员不能删这条")
    member_denied = await client.delete(
        f"/api/v1/comments/{kept.json()['data']['id']}", headers=member_headers
    )
    assert member_denied.status_code == 403
    outsider_denied = await client.delete(
        f"/api/v1/comments/{kept.json()['data']['id']}", headers=outsider_headers
    )
    assert outsider_denied.status_code == 403

    missing = await client.delete("/api/v1/comments/99999", headers=owner_headers)
    assert missing.status_code == 404


async def test_activity_trail_records_changes(client: AsyncClient) -> None:
    owner_headers, member_headers, outsider_headers, project, task = await _setup(client)
    task_id = task["id"]

    created_activities = await client.get(
        f"/api/v1/tasks/{task_id}/activities", headers=member_headers
    )
    assert created_activities.status_code == 200
    first = created_activities.json()["data"]
    assert first["total"] == 1
    assert first["items"][0]["action"] == "created"
    assert first["items"][0]["to_value"] == "评论任务"
    assert first["items"][0]["actor_username"] == "cm-owner"

    tag = await client.post(
        f"/api/v1/projects/{project['id']}/tags",
        headers=owner_headers,
        json={"name": "活动", "color": "#0f9f7f"},
    )
    assert tag.status_code == 201

    updated = await client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=member_headers,
        json={
            "title": "评论任务 v2",
            "status": "in_progress",
            "priority": "high",
            "tag_ids": [tag.json()["data"]["id"]],
        },
    )
    assert updated.status_code == 200

    await client.patch(
        f"/api/v1/tasks/{task_id}", headers=member_headers, json={"tag_ids": []}
    )
    await _post_comment(client, member_headers, task_id, "@cm-owner 进展如何")

    activities = await client.get(
        f"/api/v1/tasks/{task_id}/activities", headers=owner_headers
    )
    items = activities.json()["data"]["items"]
    actions = [item["action"] for item in items]
    assert actions[0] == "commented"
    assert "tag_removed" in actions
    assert "tag_added" in actions

    field_changes = {
        (item["field"], item["from_value"], item["to_value"])
        for item in items
        if item["action"] == "updated"
    }
    assert ("title", "评论任务", "评论任务 v2") in field_changes
    assert ("status", "todo", "in_progress") in field_changes
    assert ("priority", "medium", "high") in field_changes
    assert all(
        item["actor_username"] == "cm-member"
        for item in items
        if item["action"] != "created"
    )

    outsider = await client.get(
        f"/api/v1/tasks/{task_id}/activities", headers=outsider_headers
    )
    assert outsider.status_code == 403
