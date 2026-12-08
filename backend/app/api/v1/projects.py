"""Project CRUD and membership endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.models.enums import PROJECT_ROLE_RANK, ProjectRole, ProjectStatus
from app.models.project import Project, ProjectMember
from app.models.user import User
from app.schemas.common import Page
from app.schemas.project import (
    MemberAdd,
    MemberUpdate,
    ProjectCreate,
    ProjectDetail,
    ProjectMemberRead,
    ProjectRead,
    ProjectUpdate,
)
from app.services.projects import (
    PROJECT_LOAD_OPTIONS,
    get_project_for_user,
    project_to_detail,
    project_to_read,
    reload_project,
    role_for,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=Page[ProjectRead])
async def list_projects(
    db: DbSession,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=120),
    project_status: ProjectStatus | None = Query(default=None, alias="status"),
) -> Page[ProjectRead]:
    filters = [ProjectMember.user_id == current_user.id]
    if search:
        filters.append(Project.name.ilike(f"%{search.strip()}%"))
    if project_status:
        filters.append(Project.status == project_status)

    total = await db.scalar(
        select(func.count(Project.id))
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(*filters)
    )
    stmt = (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(*filters)
        .options(*PROJECT_LOAD_OPTIONS)
        .order_by(Project.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    projects = (await db.execute(stmt)).scalars().unique().all()

    items = []
    for project in projects:
        role = role_for(project, current_user.id)
        if role is not None:
            items.append(project_to_read(project, role))
    return Page(items=items, total=total or 0, page=page, page_size=page_size)


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate, db: DbSession, current_user: CurrentUser
) -> ProjectRead:
    project = Project(
        name=payload.name.strip(),
        description=payload.description,
        color=payload.color,
        due_date=payload.due_date,
        owner_id=current_user.id,
    )
    db.add(project)
    await db.flush()
    db.add(
        ProjectMember(project_id=project.id, user_id=current_user.id, role=ProjectRole.OWNER)
    )
    await db.commit()
    project = await reload_project(db, project.id)
    return project_to_read(project, ProjectRole.OWNER)


@router.get("/{project_id}", response_model=ProjectDetail)
async def get_project(
    project_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> ProjectDetail:
    project, role = await get_project_for_user(db, project_id, current_user)
    return project_to_detail(project, role)


@router.patch("/{project_id}", response_model=ProjectDetail)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> ProjectDetail:
    project, role = await get_project_for_user(
        db, project_id, current_user, minimum_role=ProjectRole.ADMIN
    )
    data = payload.model_dump(exclude_unset=True)
    for required in ("name", "color", "status"):
        if required in data and data[required] is None:
            data.pop(required)
    for field, value in data.items():
        setattr(project, field, value)
    await db.commit()
    await db.refresh(project)
    project = await reload_project(db, project.id)
    return project_to_detail(project, role)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID, db: DbSession, current_user: CurrentUser
) -> Response:
    project, _ = await get_project_for_user(
        db, project_id, current_user, minimum_role=ProjectRole.OWNER
    )
    await db.delete(project)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    project_id: uuid.UUID,
    payload: MemberAdd,
    db: DbSession,
    current_user: CurrentUser,
) -> ProjectMemberRead:
    project, _ = await get_project_for_user(
        db, project_id, current_user, minimum_role=ProjectRole.ADMIN
    )
    if payload.role is ProjectRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="不能直接添加项目所有者"
        )
    email = payload.email.lower()
    user = await db.scalar(select(User).where(User.email == email))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="该邮箱尚未注册")
    if any(member.user_id == user.id for member in project.members):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该用户已是项目成员")

    db.add(ProjectMember(project_id=project.id, user_id=user.id, role=payload.role))
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="该用户已是项目成员"
        ) from exc

    project = await reload_project(db, project.id)
    member = next(m for m in project.members if m.user_id == user.id)
    return ProjectMemberRead.model_validate(member)


@router.patch("/{project_id}/members/{user_id}", response_model=ProjectMemberRead)
async def update_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: MemberUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> ProjectMemberRead:
    project, _ = await get_project_for_user(
        db, project_id, current_user, minimum_role=ProjectRole.OWNER
    )
    if payload.role is ProjectRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="项目只能有一个所有者"
        )
    membership = next((m for m in project.members if m.user_id == user_id), None)
    if membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="成员不存在")
    membership.role = payload.role
    await db.commit()
    project = await reload_project(db, project.id)
    member = next(m for m in project.members if m.user_id == user_id)
    return ProjectMemberRead.model_validate(member)


@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    project, role = await get_project_for_user(db, project_id, current_user)
    membership = next((m for m in project.members if m.user_id == user_id), None)
    if membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="成员不存在")
    if membership.role is ProjectRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="不能移除项目所有者"
        )
    if (
        user_id != current_user.id
        and PROJECT_ROLE_RANK[role] < PROJECT_ROLE_RANK[ProjectRole.ADMIN]
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="当前角色无权执行此操作"
        )
    await db.delete(membership)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
