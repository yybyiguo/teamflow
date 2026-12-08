"""Project access control and output serialization."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.models.project import Project, ProjectMember
from app.models.user import User
from app.schemas.project import ProjectMemberOut, ProjectOut


def project_to_out(project: Project) -> ProjectOut:
    active_tasks = [task for task in project.tasks if task.deleted_at is None]
    return ProjectOut(
        id=project.id,
        name=project.name,
        key=project.key,
        description=project.description,
        owner_id=project.owner_id,
        status=project.status,
        created_at=project.created_at,
        updated_at=project.updated_at,
        member_count=len(project.members),
        task_count=len(active_tasks),
        done_task_count=sum(1 for task in active_tasks if task.status.value == "done"),
    )


def member_to_out(member: ProjectMember) -> ProjectMemberOut:
    return ProjectMemberOut(
        id=member.id,
        user_id=member.user_id,
        username=member.user.username,
        email=member.user.email,
        role=member.role,
        joined_at=member.joined_at,
    )


async def get_project_or_404(db: AsyncSession, project_id: int) -> Project:
    project = await db.scalar(select(Project).where(Project.id == project_id))
    if project is None:
        raise ApiError(404, "NOT_FOUND", "项目不存在")
    return project


async def get_membership(
    db: AsyncSession, project_id: int, user_id: int
) -> ProjectMember | None:
    return await db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )


async def require_project_member(
    db: AsyncSession, project: Project, user: User
) -> ProjectMember:
    membership = await get_membership(db, project.id, user.id)
    if membership is None:
        raise ApiError(403, "FORBIDDEN", "你不是该项目成员")
    return membership


def require_project_owner(project: Project, user: User) -> None:
    if project.owner_id != user.id:
        raise ApiError(403, "FORBIDDEN", "仅项目所有者可以执行此操作")


async def reload_project(db: AsyncSession, project_id: int) -> Project:
    project = await db.scalar(
        select(Project)
        .where(Project.id == project_id)
        .execution_options(populate_existing=True)
    )
    if project is None:
        raise ApiError(404, "NOT_FOUND", "项目不存在")
    return project
