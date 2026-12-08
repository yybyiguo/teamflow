"""Workspace dashboard endpoints defined by the MVP contract."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import and_, case, select

from app.api.deps import CurrentUser, DbSession
from app.models.enums import TaskStatus
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.schemas.common import ApiResponse
from app.schemas.project import ProjectsSummary, ProjectSummaryItem
from app.schemas.task import TaskOut
from app.services.tasks import task_to_out

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _member_join(user_id: int):
    return and_(
        ProjectMember.project_id == Task.project_id,
        ProjectMember.user_id == user_id,
    )


@router.get("/my-tasks", response_model=ApiResponse[list[TaskOut]])
async def my_tasks(
    db: DbSession, current_user: CurrentUser
) -> ApiResponse[list[TaskOut]]:
    query = (
        select(Task)
        .join(ProjectMember, _member_join(current_user.id))
        .where(
            Task.assignee_id == current_user.id,
            Task.status != TaskStatus.DONE,
            Task.deleted_at.is_(None),
        )
        .order_by(
            case((Task.due_date.is_(None), 1), else_=0).asc(),
            Task.due_date.asc(),
            Task.created_at.desc(),
        )
    )
    tasks = (await db.execute(query)).scalars().unique().all()
    return ApiResponse(data=[task_to_out(task) for task in tasks])


@router.get("/created-tasks", response_model=ApiResponse[list[TaskOut]])
async def created_tasks(
    db: DbSession, current_user: CurrentUser
) -> ApiResponse[list[TaskOut]]:
    query = (
        select(Task)
        .join(ProjectMember, _member_join(current_user.id))
        .where(Task.creator_id == current_user.id, Task.deleted_at.is_(None))
        .order_by(Task.created_at.desc())
    )
    tasks = (await db.execute(query)).scalars().unique().all()
    return ApiResponse(data=[task_to_out(task) for task in tasks])


@router.get("/projects-summary", response_model=ApiResponse[ProjectsSummary])
async def projects_summary(
    db: DbSession, current_user: CurrentUser
) -> ApiResponse[ProjectsSummary]:
    query = (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == current_user.id)
        .order_by(Project.updated_at.desc())
    )
    projects = (await db.execute(query)).scalars().unique().all()

    items: list[ProjectSummaryItem] = []
    for project in projects:
        active_tasks = [task for task in project.tasks if task.deleted_at is None]
        total = len(active_tasks)
        done = sum(1 for task in active_tasks if task.status == TaskStatus.DONE)
        items.append(
            ProjectSummaryItem(
                project_id=project.id,
                name=project.name,
                total=total,
                done=done,
                completion_rate=round(done / total * 100, 1) if total else 0,
            )
        )
    return ApiResponse(data=ProjectsSummary(items=items))
