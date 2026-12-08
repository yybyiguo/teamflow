"""Task CRUD, filters, sorting, permissions and soft delete tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import (
    add_project_member,
    auth_headers,
    create_project,
    register_user,
)


async def _setup(client: AsyncClient):
    owner = await register_user(client, "task-owner@example.com", "task-owner")
    member = await register_user(client, "task-member@example.com", "task-member")
    outsider = await register_user(client, "task-out@example.com", "task-out")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    outsider_headers = auth_headers(outsider["access_token"])
    project = await create_project(client, owner_headers, key="TASKS")
    await add_project_member(client, owner_headers, project["id"], "task-member")
    return owner, member, outsider, owner_headers, member_headers, outsider_headers, project


async def _create_task(
    client: AsyncClient,
    headers: dict[str, str],
    project_id: int,
    **overrides,
):
    payload = {"title": "测试任务", "priority": "medium", **overrides}
    response = await client.post(
        f"/api/v1/projects/{project_id}/tasks", headers=headers, json=payload
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def test_task_filters_sorting_and_pagination(client: AsyncClient) -> None:
    owner, member, _, owner_headers, member_headers, outsider_headers, project = (
        await _setup(client)
    )

    low = await _create_task(
        client, owner_headers, project["id"], title="低优先级任务", priority="low"
    )
    urgent = await _create_task(
        client,
        owner_headers,
        project["id"],
        title="紧急 Banner",
        description="移动端优先",
        priority="urgent",
        assignee_id=member["user"]["id"],
    )
    medium = await _create_task(
        client, owner_headers, project["id"], title="普通任务", status="in_progress"
    )

    listed = await client.get(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=member_headers,
        params={"page_size": 2},
    )
    assert listed.status_code == 200
    page = listed.json()["data"]
    assert page["total"] == 3
    assert len(page["items"]) == 2
    assert page["page"] == 1
    assert page["page_size"] == 2

    by_priority = await client.get(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        params={"priority": "urgent"},
    )
    assert [task["id"] for task in by_priority.json()["data"]["items"]] == [urgent["id"]]

    by_keyword = await client.get(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        params={"keyword": "Banner"},
    )
    assert by_keyword.json()["data"]["total"] == 1
    assert by_keyword.json()["data"]["items"][0]["id"] == urgent["id"]

    sorted_priority = await client.get(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        params={"sort_by": "priority", "order": "desc", "page_size": 100},
    )
    ids = [task["id"] for task in sorted_priority.json()["data"]["items"]]
    assert ids[:3] == [urgent["id"], medium["id"], low["id"]]

    outsider = await client.get(
        f"/api/v1/projects/{project['id']}/tasks", headers=outsider_headers
    )
    assert outsider.status_code == 403


async def test_task_create_update_and_direct_access(client: AsyncClient) -> None:
    owner, member, outsider, owner_headers, member_headers, outsider_headers, project = (
        await _setup(client)
    )

    invalid_assignee = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        json={"title": "非法负责人", "assignee_id": outsider["user"]["id"]},
    )
    assert invalid_assignee.status_code == 400
    assert invalid_assignee.json()["error"]["code"] == "VALIDATION_ERROR"

    task = await _create_task(
        client,
        owner_headers,
        project["id"],
        title="设计首页 Banner",
        description="移动端优先",
        priority="high",
        assignee_id=member["user"]["id"],
    )
    assert task["project_id"] == project["id"]
    assert task["creator_id"] == owner["user"]["id"]
    assert task["assignee_id"] == member["user"]["id"]

    direct = await client.get(f"/api/v1/tasks/{task['id']}", headers=member_headers)
    assert direct.status_code == 200
    assert direct.json()["data"]["title"] == "设计首页 Banner"

    outsider_read = await client.get(
        f"/api/v1/tasks/{task['id']}", headers=outsider_headers
    )
    assert outsider_read.status_code == 403

    updated = await client.patch(
        f"/api/v1/tasks/{task['id']}",
        headers=member_headers,
        json={"status": "in_progress", "assignee_id": None},
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["status"] == "in_progress"
    assert updated.json()["data"]["assignee_id"] is None

    invalid_update = await client.patch(
        f"/api/v1/tasks/{task['id']}",
        headers=member_headers,
        json={"assignee_id": outsider["user"]["id"]},
    )
    assert invalid_update.status_code == 400

    missing = await client.get("/api/v1/tasks/99999", headers=owner_headers)
    assert missing.status_code == 404


async def test_task_delete_permissions_and_soft_delete(client: AsyncClient) -> None:
    owner, member, _, owner_headers, member_headers, _, project = await _setup(client)

    owner_task = await _create_task(
        client, owner_headers, project["id"], title="Owner 创建的任务"
    )
    member_cannot_delete = await client.delete(
        f"/api/v1/tasks/{owner_task['id']}", headers=member_headers
    )
    assert member_cannot_delete.status_code == 403

    owner_deleted = await client.delete(
        f"/api/v1/tasks/{owner_task['id']}", headers=owner_headers
    )
    assert owner_deleted.status_code == 204

    gone = await client.get(f"/api/v1/tasks/{owner_task['id']}", headers=owner_headers)
    assert gone.status_code == 404
    remaining = await client.get(
        f"/api/v1/projects/{project['id']}/tasks", headers=owner_headers
    )
    assert remaining.json()["data"]["total"] == 0

    member_task = await _create_task(
        client, member_headers, project["id"], title="Member 创建的任务"
    )
    member_deleted = await client.delete(
        f"/api/v1/tasks/{member_task['id']}", headers=member_headers
    )
    assert member_deleted.status_code == 204

    another_member_task = await _create_task(
        client, member_headers, project["id"], title="待 Owner 删除"
    )
    owner_deleted_member_task = await client.delete(
        f"/api/v1/tasks/{another_member_task['id']}", headers=owner_headers
    )
    assert owner_deleted_member_task.status_code == 204
