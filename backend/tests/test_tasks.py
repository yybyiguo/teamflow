"""Task workflows, filtering and dashboard aggregate tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from httpx import AsyncClient

from tests.conftest import register_user


async def _setup_project(client: AsyncClient, auth_headers):
    owner = await register_user(client, "task-owner@example.com", "任务负责人")
    mate = await register_user(client, "task-mate@example.com", "协作成员")
    outsider = await register_user(client, "task-outsider@example.com", "外部成员")
    owner_headers = auth_headers(owner["access_token"])
    mate_headers = auth_headers(mate["access_token"])
    outsider_headers = auth_headers(outsider["access_token"])

    created = await client.post(
        "/api/v1/projects",
        headers=owner_headers,
        json={"name": "任务测试项目", "color": "#0f766e"},
    )
    assert created.status_code == 201, created.text
    project = created.json()
    add = await client.post(
        f"/api/v1/projects/{project['id']}/members",
        headers=owner_headers,
        json={"email": "task-mate@example.com", "role": "member"},
    )
    assert add.status_code == 201, add.text
    return owner, mate, outsider, owner_headers, mate_headers, outsider_headers, project


async def test_task_crud_filters_and_dashboard(client: AsyncClient, auth_headers) -> None:
    owner, mate, outsider, owner_headers, mate_headers, outsider_headers, project = (
        await _setup_project(client, auth_headers)
    )
    project_id = project["id"]
    today = datetime.now(UTC).date()

    overdue = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={
            "title": "已经过期的任务",
            "priority": "urgent",
            "assignee_id": mate["user"]["id"],
            "due_date": str(today - timedelta(days=2)),
        },
    )
    assert overdue.status_code == 201, overdue.text
    assert overdue.json()["project_name"] == "任务测试项目"
    assert overdue.json()["assignee"]["id"] == mate["user"]["id"]

    in_progress = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={
            "title": "进行中的任务",
            "status": "in_progress",
            "priority": "high",
            "assignee_id": owner["user"]["id"],
            "due_date": str(today + timedelta(days=2)),
        },
    )
    assert in_progress.status_code == 201

    done = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={"title": "已完成的任务", "status": "done", "assignee_id": owner["user"]["id"]},
    )
    assert done.status_code == 201

    invalid_assignee = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={"title": "非法负责人", "assignee_id": outsider["user"]["id"]},
    )
    assert invalid_assignee.status_code == 422

    listed = await client.get(f"/api/v1/projects/{project_id}/tasks", headers=owner_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 3

    todo_only = await client.get(
        f"/api/v1/projects/{project_id}/tasks?status=todo", headers=owner_headers
    )
    assert [task["title"] for task in todo_only.json()] == ["已经过期的任务"]

    mate_tasks = await client.get("/api/v1/tasks/mine", headers=mate_headers)
    assert mate_tasks.status_code == 200
    assert len(mate_tasks.json()) == 1
    assert mate_tasks.json()[0]["project_name"] == "任务测试项目"

    outsider_read = await client.get(
        f"/api/v1/projects/{project_id}/tasks", headers=outsider_headers
    )
    assert outsider_read.status_code == 404

    moved = await client.patch(
        f"/api/v1/projects/{project_id}/tasks/{overdue.json()['id']}",
        headers=mate_headers,
        json={"status": "done"},
    )
    assert moved.status_code == 200
    assert moved.json()["status"] == "done"

    summary = await client.get("/api/v1/dashboard/summary", headers=owner_headers)
    assert summary.status_code == 200, summary.text
    body = summary.json()
    assert body["total_projects"] == 1
    assert body["active_projects"] == 1
    assert body["total_tasks"] == 3
    assert body["completed_tasks"] == 2
    assert body["tasks_by_status"] == {"todo": 0, "in_progress": 1, "done": 2}
    assert body["overdue_tasks"] == 0
    assert body["due_this_week"] == 1
    assert body["recent_projects"][0]["id"] == project_id
    assert len(body["my_open_tasks"]) == 1

    deleted = await client.delete(
        f"/api/v1/projects/{project_id}/tasks/{in_progress.json()['id']}",
        headers=owner_headers,
    )
    assert deleted.status_code == 204
    remaining = await client.get(f"/api/v1/projects/{project_id}/tasks", headers=owner_headers)
    assert len(remaining.json()) == 2

    removed = await client.delete(
        f"/api/v1/projects/{project_id}/members/{mate['user']['id']}",
        headers=owner_headers,
    )
    assert removed.status_code == 204
    orphaned = await client.get("/api/v1/tasks/mine", headers=mate_headers)
    assert orphaned.status_code == 200
    assert orphaned.json() == []
