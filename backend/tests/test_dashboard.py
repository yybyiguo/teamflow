"""Dashboard endpoint tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import (
    add_project_member,
    auth_headers,
    create_project,
    register_user,
)


async def test_dashboard_endpoints(client: AsyncClient) -> None:
    owner = await register_user(client, "dash-owner@example.com", "dash-owner")
    member = await register_user(client, "dash-member@example.com", "dash-member")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    project = await create_project(client, owner_headers, key="DASH")
    await add_project_member(client, owner_headers, project["id"], "dash-member")

    todo = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        json={
            "title": "我的待办",
            "assignee_id": owner["user"]["id"],
            "due_date": "2026-12-20",
        },
    )
    assert todo.status_code == 201

    done = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        json={
            "title": "已完成任务",
            "status": "done",
            "assignee_id": owner["user"]["id"],
        },
    )
    assert done.status_code == 201

    assigned_to_member = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        json={"title": "成员任务", "assignee_id": member["user"]["id"]},
    )
    assert assigned_to_member.status_code == 201

    my_tasks = await client.get("/api/v1/dashboard/my-tasks", headers=owner_headers)
    assert my_tasks.status_code == 200
    items = my_tasks.json()["data"]
    assert [task["title"] for task in items] == ["我的待办"]

    member_tasks = await client.get("/api/v1/dashboard/my-tasks", headers=member_headers)
    assert len(member_tasks.json()["data"]) == 1

    created = await client.get(
        "/api/v1/dashboard/created-tasks", headers=owner_headers
    )
    assert created.status_code == 200
    assert len(created.json()["data"]) == 3

    summary = await client.get(
        "/api/v1/dashboard/projects-summary", headers=owner_headers
    )
    assert summary.status_code == 200
    item = summary.json()["data"]["items"][0]
    assert item["project_id"] == project["id"]
    assert item["total"] == 3
    assert item["done"] == 1
    assert item["completion_rate"] == 33.3

    removed = await client.delete(
        f"/api/v1/projects/{project['id']}/members/{member['user']['id']}",
        headers=owner_headers,
    )
    assert removed.status_code == 204

    after_removal = await client.get(
        "/api/v1/dashboard/my-tasks", headers=member_headers
    )
    assert after_removal.json()["data"] == []
