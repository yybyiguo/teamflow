"""Dashboard aggregates for the signed-in user."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter
from sqlalchemy import and_, func, select
from sqlalchemy.orm import joinedload

from app.api.deps import CurrentUser, DbSession
from app.models.enums import ProjectStatus, TaskStatus
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.schemas.task import DashboardSummary
from app.services.projects import (
    PROJECT_LOAD_OPTIONS,
    project_to_read,
    role_for,
    task_to_read,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def get_summary(db: DbSession, current_user: CurrentUser) -> DashboardSummary:
    today = datetime.now(UTC).date()
    end_of_week = today + timedelta(days=7)

    project_counts = dict(
        (
            await db.execute(
                select(Project.status, func.count(Project.id))
                .join(ProjectMember, ProjectMember.project_id == Project.id)
                .where(ProjectMember.user_id == current_user.id)
                .group_by(Project.status)
            )
        ).all()
    )
    total_projects = sum(project_counts.values())

    task_counts = dict(
        (
            await db.execute(
                select(Task.status, func.count(Task.id))
                .join(ProjectMember, ProjectMember.project_id == Task.project_id)
                .where(ProjectMember.user_id == current_user.id)
                .group_by(Task.status)
            )
        ).all()
    )
    total_tasks = sum(task_counts.values())
    completed_tasks = int(task_counts.get(TaskStatus.DONE, 0))

    overdue_tasks = await db.scalar(
        select(func.count(Task.id))
        .join(ProjectMember, ProjectMember.project_id == Task.project_id)
        .where(
            ProjectMember.user_id == current_user.id,
            Task.status != TaskStatus.DONE,
            Task.due_date.is_not(None),
            Task.due_date < today,
        )
    )
    due_this_week = await db.scalar(
        select(func.count(Task.id))
        .join(ProjectMember, ProjectMember.project_id == Task.project_id)
        .where(
            ProjectMember.user_id == current_user.id,
            Task.status != TaskStatus.DONE,
            Task.due_date.between(today, end_of_week),
        )
    )

    recent_stmt = (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == current_user.id)
        .options(*PROJECT_LOAD_OPTIONS)
        .order_by(Project.updated_at.desc())
        .limit(3)
    )
    recent_projects = (await db.execute(recent_stmt)).scalars().unique().all()
    recent = []
    for project in recent_projects:
        role = role_for(project, current_user.id)
        if role is not None:
            recent.append(project_to_read(project, role))

    my_tasks_stmt = (
        select(Task)
        .join(
            ProjectMember,
            and_(
                ProjectMember.project_id == Task.project_id,
                ProjectMember.user_id == current_user.id,
            ),
        )
        .where(Task.assignee_id == current_user.id, Task.status != TaskStatus.DONE)
        .options(joinedload(Task.project))
        .order_by(Task.due_date.is_(None), Task.due_date.asc(), Task.created_at.desc())
        .limit(5)
    )
    my_tasks = (await db.execute(my_tasks_stmt)).scalars().unique().all()

    tasks_by_status = {status.value: int(task_counts.get(status, 0)) for status in TaskStatus}

    return DashboardSummary(
        total_projects=total_projects,
        active_projects=int(project_counts.get(ProjectStatus.ACTIVE, 0)),
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        overdue_tasks=int(overdue_tasks or 0),
        due_this_week=int(due_this_week or 0),
        tasks_by_status=tasks_by_status,
        recent_projects=recent,
        my_open_tasks=[task_to_read(task, task.project.name) for task in my_tasks],
    )
