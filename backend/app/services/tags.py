"""Tag lookup, validation and task-tag synchronisation."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.models.project import Project, ProjectMember
from app.models.tag import Tag
from app.models.task import Task
from app.models.user import User
from app.schemas.tag import TagOut
from app.services.projects import get_project_or_404, require_project_member


def tag_to_out(tag: Tag) -> TagOut:
    return TagOut.model_validate(tag)


async def get_tag_or_404(db: AsyncSession, tag_id: int) -> Tag:
    tag = await db.get(Tag, tag_id)
    if tag is None:
        raise ApiError(404, "NOT_FOUND", "标签不存在")
    return tag


async def get_tag_context(
    db: AsyncSession, tag_id: int, user: User
) -> tuple[Tag, Project, ProjectMember]:
    tag = await get_tag_or_404(db, tag_id)
    project = await get_project_or_404(db, tag.project_id)
    membership = await require_project_member(db, project, user)
    return tag, project, membership


async def load_tags_by_ids(
    db: AsyncSession, project_id: int, tag_ids: list[int]
) -> list[Tag]:
    """Load tags that belong to the project, rejecting foreign or missing ids."""
    unique_ids = set(tag_ids)
    if not unique_ids:
        return []
    tags = (
        (
            await db.execute(
                select(Tag).where(Tag.project_id == project_id, Tag.id.in_(unique_ids))
            )
        )
        .scalars()
        .all()
    )
    if len(tags) != len(unique_ids):
        raise ApiError(400, "VALIDATION_ERROR", "标签不存在或不属于该项目")
    return list(tags)


async def replace_task_tags(db: AsyncSession, task: Task, tag_ids: list[int]) -> None:
    task.tags = await load_tags_by_ids(db, task.project_id, tag_ids)
