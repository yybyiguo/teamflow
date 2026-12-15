"""Project tag CRUD, task tagging and tag/date filtering tests."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import (
    add_project_member,
    auth_headers,
    create_project,
    register_user,
)


async def _setup(client: AsyncClient):
    owner = await register_user(client, "tag-owner@example.com", "tag-owner")
    member = await register_user(client, "tag-member@example.com", "tag-member")
    outsider = await register_user(client, "tag-out@example.com", "tag-out")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    outsider_headers = auth_headers(outsider["access_token"])
    project = await create_project(client, owner_headers, key="TAGS")
    await add_project_member(client, owner_headers, project["id"], "tag-member")
    return owner_headers, member_headers, outsider_headers, project


async def _create_tag(
    client: AsyncClient,
    headers: dict[str, str],
    project_id: int,
    name: str,
    color: str = "#22c55e",
) -> dict:
    response = await client.post(
        f"/api/v1/projects/{project_id}/tags",
        headers=headers,
        json={"name": name, "color": color},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def _create_task(
    client: AsyncClient,
    headers: dict[str, str],
    project_id: int,
    **payload,
) -> dict:
    response = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=headers,
        json={"title": "标签任务", **payload},
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def test_tag_crud_permissions_and_conflicts(client: AsyncClient) -> None:
    owner_headers, member_headers, outsider_headers, project = await _setup(client)
    base = f"/api/v1/projects/{project['id']}/tags"

    created = await _create_tag(client, owner_headers, project["id"], "前端")
    assert created["name"] == "前端"
    assert created["project_id"] == project["id"]

    duplicate = await client.post(
        base, headers=owner_headers, json={"name": "前端", "color": "#000000"}
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "CONFLICT"

    invalid_color = await client.post(
        base, headers=owner_headers, json={"name": "后端", "color": "red"}
    )
    assert invalid_color.status_code == 400
    assert invalid_color.json()["error"]["code"] == "VALIDATION_ERROR"

    listed = await client.get(base, headers=member_headers)
    assert listed.status_code == 200
    assert [tag["name"] for tag in listed.json()["data"]] == ["前端"]

    outsider_list = await client.get(base, headers=outsider_headers)
    assert outsider_list.status_code == 403

    renamed = await client.patch(
        f"/api/v1/tags/{created['id']}",
        headers=member_headers,
        json={"name": "前端 UI", "color": "#0ea5e9"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["data"]["name"] == "前端 UI"
    assert renamed.json()["data"]["color"] == "#0ea5e9"

    conflict_target = await _create_tag(client, owner_headers, project["id"], "后端")
    rename_conflict = await client.patch(
        f"/api/v1/tags/{conflict_target['id']}",
        headers=owner_headers,
        json={"name": "前端 UI"},
    )
    assert rename_conflict.status_code == 409

    outsider_update = await client.patch(
        f"/api/v1/tags/{created['id']}", headers=outsider_headers, json={"name": "越权"}
    )
    assert outsider_update.status_code == 403

    deleted = await client.delete(
        f"/api/v1/tags/{conflict_target['id']}", headers=owner_headers
    )
    assert deleted.status_code == 204
    missing = await client.patch(
        f"/api/v1/tags/{conflict_target['id']}", headers=owner_headers, json={"name": "x"}
    )
    assert missing.status_code == 404


async def test_task_tags_and_filters(client: AsyncClient) -> None:
    owner_headers, member_headers, _, project = await _setup(client)
    project_id = project["id"]

    frontend = await _create_tag(client, owner_headers, project_id, "前端")
    backend = await _create_tag(client, owner_headers, project_id, "后端")

    other_project = await create_project(client, owner_headers, key="OTHER")
    foreign_tag = await _create_tag(client, owner_headers, other_project["id"], "外部")

    cross_project = await client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=owner_headers,
        json={"title": "跨项目标签", "tag_ids": [foreign_tag["id"]]},
    )
    assert cross_project.status_code == 400
    assert cross_project.json()["error"]["code"] == "VALIDATION_ERROR"

    tagged = await _create_task(
        client, owner_headers, project_id, tag_ids=[frontend["id"], backend["id"]]
    )
    assert {tag["name"] for tag in tagged["tags"]} == {"前端", "后端"}

    untagged = await _create_task(client, owner_headers, project_id, title="无标签任务")
    assert untagged["tags"] == []

    due_early = await _create_task(
        client, owner_headers, project_id, title="早截止", due_date="2026-01-05"
    )
    due_late = await _create_task(
        client,
        owner_headers,
        project_id,
        title="晚截止",
        due_date="2026-03-20",
        tag_ids=[backend["id"]],
    )

    list_url = f"/api/v1/projects/{project_id}/tasks"
    by_frontend = await client.get(
        list_url, headers=member_headers, params={"tag_ids": frontend["id"]}
    )
    assert [item["id"] for item in by_frontend.json()["data"]["items"]] == [tagged["id"]]

    by_either = await client.get(
        list_url,
        headers=member_headers,
        params=[("tag_ids", frontend["id"]), ("tag_ids", backend["id"])],
    )
    assert {item["id"] for item in by_either.json()["data"]["items"]} == {
        tagged["id"],
        due_late["id"],
    }

    in_range = await client.get(
        list_url,
        headers=member_headers,
        params={"due_from": "2026-01-01", "due_to": "2026-02-01"},
    )
    assert [item["id"] for item in in_range.json()["data"]["items"]] == [due_early["id"]]

    cleared = await client.patch(
        f"/api/v1/tasks/{tagged['id']}", headers=member_headers, json={"tag_ids": []}
    )
    assert cleared.status_code == 200
    assert cleared.json()["data"]["tags"] == []

    replaced = await client.patch(
        f"/api/v1/tasks/{tagged['id']}",
        headers=member_headers,
        json={"tag_ids": [backend["id"]]},
    )
    assert [tag["id"] for tag in replaced.json()["data"]["tags"]] == [backend["id"]]

    untouched = await client.patch(
        f"/api/v1/tasks/{tagged['id']}", headers=member_headers, json={"title": "改名"}
    )
    assert [tag["id"] for tag in untouched.json()["data"]["tags"]] == [backend["id"]]

    unknown_tag = await client.patch(
        f"/api/v1/tasks/{tagged['id']}",
        headers=member_headers,
        json={"tag_ids": [99999]},
    )
    assert unknown_tag.status_code == 400

    deleted = await client.delete(
        f"/api/v1/tags/{backend['id']}", headers=owner_headers
    )
    assert deleted.status_code == 204
    refreshed = await client.get(f"/api/v1/tasks/{tagged['id']}", headers=owner_headers)
    assert refreshed.json()["data"]["tags"] == []

    sorted_recent = await client.get(
        list_url,
        headers=owner_headers,
        params={"sort_by": "updated_at", "order": "desc", "page_size": 100},
    )
    assert sorted_recent.status_code == 200
    assert sorted_recent.json()["data"]["items"][0]["id"] == tagged["id"]
