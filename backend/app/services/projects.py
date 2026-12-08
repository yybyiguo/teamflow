"""Project access control and response serialization."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.models.enums import PROJECT_ROLE_RANK, ProjectRole, TaskStatus
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.models.user import User
from app.schemas.project import ProjectDetail, ProjectMemberRead, ProjectRead
from app.schemas.task import TaskRead

PROJECT_LOAD_OPTIONS = (
    selectinload(Project.members).joinedload(ProjectMember.user),
    selectinload(Project.tasks),
    joinedload(Project.owner),
)


def role_for(project: Project, user_id: uuid.UUID) -> ProjectRole | None:
    for membership in project.members:
        if membership.user_id == user_id:
            return membership.role
    return None


def project_to_read(project: Project, role: ProjectRole) -> ProjectRead:
    tasks = project.tasks
    return ProjectRead(
        id=project.id,
        name=project.name,
        description=project.description,
        color=project.color,
        status=project.status,
        due_date=project.due_date,
        owner_id=project.owner_id,
        created_at=project.created_at,
        updated_at=project.updated_at,
        role=role,
        member_count=len(project.members),
        task_count=len(tasks),
        completed_task_count=sum(1 for task in tasks if task.status is TaskStatus.DONE),
    )


def project_to_detail(project: Project, role: ProjectRole) -> ProjectDetail:
    base = project_to_read(project, role)
    members = sorted(project.members, key=lambda m: PROJECT_ROLE_RANK[m.role], reverse=True)
    return ProjectDetail(
        **base.model_dump(),
        members=[ProjectMemberRead.model_validate(member) for member in members],
    )


async def get_project_for_user(
    db: AsyncSession,
    project_id: uuid.UUID,
    user: User,
    minimum_role: ProjectRole | None = None,
) -> tuple[Project, ProjectRole]:
    stmt = (
        select(Project)
        .where(Project.id == project_id)
        .options(*PROJECT_LOAD_OPTIONS)
    )
    project = (await db.execute(stmt)).scalars().unique().one_or_none()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")

    role = role_for(project, user.id)
    if role is None:
        # Do not reveal projects the caller does not belong to.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="项目不存在")

    if minimum_role and PROJECT_ROLE_RANK[role] < PROJECT_ROLE_RANK[minimum_role]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="当前角色无权执行此操作")
    return project, role


async def reload_project(db: AsyncSession, project_id: uuid.UUID) -> Project:
    stmt = (
        select(Project)
        .where(Project.id == project_id)
        .options(*PROJECT_LOAD_OPTIONS)
        .execution_options(populate_existing=True)
    )
    return (await db.execute(stmt)).scalars().unique().one()


def ensure_assignee_is_member(project: Project, assignee_id: uuid.UUID | None) -> None:
    if assignee_id is None:
        return
    if all(member.user_id != assignee_id for member in project.members):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="负责人必须是项目成员",
        )


def task_to_read(task: Task, project_name: str | None = None) -> TaskRead:
    data = TaskRead.model_validate(task)
    data.project_name = project_name
    return data


def days_from_today(value: date | None) -> int | None:
    if value is None:
        return None
    return (value - datetime.now(UTC).date()).days
