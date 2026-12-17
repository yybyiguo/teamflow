"""Task attachment upload, download, deletion and size limits."""

from __future__ import annotations

from pathlib import Path

import pytest
from httpx import AsyncClient

from app.core.config import settings
from tests.conftest import (
    add_project_member,
    auth_headers,
    create_project,
    register_user,
)


@pytest.fixture(autouse=True)
def isolated_upload_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    upload_dir = tmp_path / "uploads"
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))
    monkeypatch.setattr(settings, "max_upload_size_bytes", 1024 * 1024)
    return upload_dir


async def _setup(client: AsyncClient):
    owner = await register_user(client, "at-owner@example.com", "at-owner")
    member = await register_user(client, "at-member@example.com", "at-member")
    outsider = await register_user(client, "at-out@example.com", "at-out")
    owner_headers = auth_headers(owner["access_token"])
    member_headers = auth_headers(member["access_token"])
    outsider_headers = auth_headers(outsider["access_token"])
    project = await create_project(client, owner_headers, key="FILES")
    await add_project_member(client, owner_headers, project["id"], "at-member")

    response = await client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=owner_headers,
        json={"title": "附件任务"},
    )
    assert response.status_code == 201, response.text
    task = response.json()["data"]
    return owner, owner_headers, member_headers, outsider_headers, task


async def _upload(
    client: AsyncClient,
    headers: dict[str, str],
    task_id: int,
    name: str,
    content: bytes,
    content_type: str = "text/plain",
):
    return await client.post(
        f"/api/v1/tasks/{task_id}/attachments",
        headers=headers,
        files={"file": (name, content, content_type)},
    )


async def test_attachment_lifecycle_and_permissions(
    client: AsyncClient, isolated_upload_dir: Path
) -> None:
    owner, owner_headers, member_headers, outsider_headers, task = await _setup(client)
    task_id = task["id"]

    uploaded = await _upload(client, owner_headers, task_id, "note.txt", b"hello world")
    assert uploaded.status_code == 201, uploaded.text
    attachment = uploaded.json()["data"]
    assert attachment["file_name"] == "note.txt"
    assert attachment["size_bytes"] == 11
    assert attachment["content_type"] == "text/plain"
    assert attachment["uploader_id"] == owner["user"]["id"]
    assert list((isolated_upload_dir / "tasks" / str(task_id)).iterdir())

    listed = await client.get(
        f"/api/v1/tasks/{task_id}/attachments", headers=member_headers
    )
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["data"]] == [attachment["id"]]

    download = await client.get(
        f"/api/v1/attachments/{attachment['id']}/download", headers=member_headers
    )
    assert download.status_code == 200
    assert download.content == b"hello world"
    assert "attachment" in download.headers["content-disposition"]

    assert (
        await client.get(f"/api/v1/tasks/{task_id}/attachments", headers=outsider_headers)
    ).status_code == 403
    assert (
        await client.get(
            f"/api/v1/attachments/{attachment['id']}/download",
            headers=outsider_headers,
        )
    ).status_code == 403
    assert (
        await _upload(client, outsider_headers, task_id, "note.txt", b"nope")
    ).status_code == 403

    rejected = await _upload(client, owner_headers, task_id, "evil.exe", b"binary")
    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "VALIDATION_ERROR"

    member_upload = await _upload(
        client, member_headers, task_id, "design.png", b"\x89PNG", "image/png"
    )
    assert member_upload.status_code == 201
    member_attachment = member_upload.json()["data"]

    owner_delete_member = await client.delete(
        f"/api/v1/attachments/{member_attachment['id']}", headers=owner_headers
    )
    assert owner_delete_member.status_code == 204

    keeper = await _upload(client, member_headers, task_id, "spec.pdf", b"%PDF")
    assert keeper.status_code == 201
    member_delete_others = await client.delete(
        f"/api/v1/attachments/{attachment['id']}", headers=member_headers
    )
    assert member_delete_others.status_code == 403

    owner_delete = await client.delete(
        f"/api/v1/attachments/{attachment['id']}", headers=owner_headers
    )
    assert owner_delete.status_code == 204
    missing = await client.get(
        f"/api/v1/attachments/{attachment['id']}/download", headers=owner_headers
    )
    assert missing.status_code == 404
    assert not any(
        path.suffix == ".txt"
        for path in (isolated_upload_dir / "tasks" / str(task_id)).glob("*")
    )

    activities = await client.get(
        f"/api/v1/tasks/{task_id}/activities", headers=owner_headers
    )
    actions = [item["action"] for item in activities.json()["data"]["items"]]
    assert "attachment_added" in actions
    assert "attachment_removed" in actions


async def test_attachment_rejects_empty_file(
    client: AsyncClient, isolated_upload_dir: Path
) -> None:
    _, owner_headers, _, _, task = await _setup(client)

    response = await _upload(client, owner_headers, task["id"], "empty.png", b"", "image/png")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert not any((isolated_upload_dir / "tasks" / str(task["id"])).glob("*"))


async def test_attachment_rejects_oversized_file(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, isolated_upload_dir: Path
) -> None:
    _, owner_headers, _, _, task = await _setup(client)
    monkeypatch.setattr(settings, "max_upload_size_bytes", 4)

    response = await _upload(client, owner_headers, task["id"], "big.txt", b"0123456789")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert not any((isolated_upload_dir / "tasks" / str(task["id"])).glob("*"))
