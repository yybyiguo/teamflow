"""Task lookup, membership checks and serialization."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.models.user import User
from app.schemas.task import TaskOut
from app.services.projects import get_project_or_404, require_project_member


def task_to_out(task: Task) -> TaskOut:
    return TaskOut.model_validate(task)


async def get_active_task(db: AsyncSession, task_id: int) -> Task:
    task = await db.scalar(
        select(Task).where(Task.id == task_id, Task.deleted_at.is_(None))
    )
    if task is None:
        raise ApiError(404, "NOT_FOUND", "任务不存在")
    return task


async def get_task_context(
    db: AsyncSession, task_id: int, user: User
) -> tuple[Task, Project, ProjectMember]:
    """Return the active task plus its project and the caller's membership."""
    task = await get_active_task(db, task_id)
    project = await get_project_or_404(db, task.project_id)
    membership = await require_project_member(db, project, user)
    return task, project, membership


async def ensure_assignee_is_member(
    db: AsyncSession, project_id: int, assignee_id: int | None
) -> None:
    if assignee_id is None:
        return
    membership = await db.scalar(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == assignee_id,
        )
    )
    if membership is None:
        raise ApiError(400, "VALIDATION_ERROR", "负责人必须是项目成员")
