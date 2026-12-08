"""Project CRUD, archive and membership endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.core.errors import ApiError
from app.models.enums import MemberRole, ProjectStatus
from app.models.project import Project, ProjectMember
from app.models.user import User
from app.schemas.common import ApiResponse, PageResult
from app.schemas.project import (
    MemberAdd,
    ProjectCreate,
    ProjectMemberOut,
    ProjectOut,
    ProjectUpdate,
)
from app.services.projects import (
    get_project_or_404,
    member_to_out,
    project_to_out,
    reload_project,
    require_project_member,
    require_project_owner,
)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=ApiResponse[PageResult[ProjectOut]])
async def list_projects(
    db: DbSession,
    current_user: CurrentUser,
    project_status: ProjectStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[PageResult[ProjectOut]]:
    filters = [ProjectMember.user_id == current_user.id]
    if project_status is not None:
        filters.append(Project.status == project_status)

    total = await db.scalar(
        select(func.count(Project.id))
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(*filters)
    )
    query = (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(*filters)
        .order_by(Project.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    projects = (await db.execute(query)).scalars().unique().all()
    return ApiResponse(
        data=PageResult(
            items=[project_to_out(project) for project in projects],
            total=total or 0,
            page=page,
            page_size=page_size,
        )
    )


@router.post("", response_model=ApiResponse[ProjectOut], status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate, db: DbSession, current_user: CurrentUser
) -> ApiResponse[ProjectOut]:
    existing = await db.scalar(select(Project.id).where(Project.key == payload.key))
    if existing:
        raise ApiError(409, "CONFLICT", "项目 key 已存在")

    project = Project(
        name=payload.name,
        key=payload.key,
        description=payload.description,
        owner_id=current_user.id,
    )
    db.add(project)
    try:
        await db.flush()
        db.add(
            ProjectMember(
                project_id=project.id,
                user_id=current_user.id,
                role=MemberRole.OWNER,
            )
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ApiError(409, "CONFLICT", "项目 key 已存在") from exc

    project = await reload_project(db, project.id)
    return ApiResponse(data=project_to_out(project))


@router.get("/{project_id}", response_model=ApiResponse[ProjectOut])
async def get_project(
    project_id: int, db: DbSession, current_user: CurrentUser
) -> ApiResponse[ProjectOut]:
    project = await get_project_or_404(db, project_id)
    await require_project_member(db, project, current_user)
    return ApiResponse(data=project_to_out(project))


@router.patch("/{project_id}", response_model=ApiResponse[ProjectOut])
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[ProjectOut]:
    project = await get_project_or_404(db, project_id)
    require_project_owner(project, current_user)

    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is None:
        data.pop("name")
    for field, value in data.items():
        setattr(project, field, value)
    await db.commit()
    project = await reload_project(db, project.id)
    return ApiResponse(data=project_to_out(project))


@router.post("/{project_id}/archive", response_model=ApiResponse[ProjectOut])
async def archive_project(
    project_id: int, db: DbSession, current_user: CurrentUser
) -> ApiResponse[ProjectOut]:
    project = await get_project_or_404(db, project_id)
    require_project_owner(project, current_user)
    project.status = ProjectStatus.ARCHIVED
    await db.commit()
    project = await reload_project(db, project.id)
    return ApiResponse(data=project_to_out(project))


@router.post("/{project_id}/unarchive", response_model=ApiResponse[ProjectOut])
async def unarchive_project(
    project_id: int, db: DbSession, current_user: CurrentUser
) -> ApiResponse[ProjectOut]:
    project = await get_project_or_404(db, project_id)
    require_project_owner(project, current_user)
    project.status = ProjectStatus.ACTIVE
    await db.commit()
    project = await reload_project(db, project.id)
    return ApiResponse(data=project_to_out(project))


@router.get(
    "/{project_id}/members", response_model=ApiResponse[list[ProjectMemberOut]]
)
async def list_members(
    project_id: int, db: DbSession, current_user: CurrentUser
) -> ApiResponse[list[ProjectMemberOut]]:
    project = await get_project_or_404(db, project_id)
    await require_project_member(db, project, current_user)
    members = (
        (
            await db.execute(
                select(ProjectMember)
                .where(ProjectMember.project_id == project.id)
                .order_by(ProjectMember.joined_at.asc())
            )
        )
        .scalars()
        .unique()
        .all()
    )
    return ApiResponse(data=[member_to_out(member) for member in members])


@router.post(
    "/{project_id}/members",
    response_model=ApiResponse[ProjectMemberOut],
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    project_id: int,
    payload: MemberAdd,
    db: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[ProjectMemberOut]:
    project = await get_project_or_404(db, project_id)
    require_project_owner(project, current_user)

    conditions = []
    if payload.email is not None:
        conditions.append(User.email == payload.email.lower())
    if payload.username is not None:
        conditions.append(User.username == payload.username)
    user = await db.scalar(select(User).where(or_(*conditions)))
    if user is None:
        raise ApiError(404, "NOT_FOUND", "用户不存在")

    existing = await db.scalar(
        select(ProjectMember.id).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == user.id,
        )
    )
    if existing:
        raise ApiError(409, "CONFLICT", "该用户已是项目成员")

    member = ProjectMember(
        project_id=project.id, user_id=user.id, role=MemberRole.MEMBER
    )
    db.add(member)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ApiError(409, "CONFLICT", "该用户已是项目成员") from exc

    member = await db.scalar(
        select(ProjectMember)
        .where(ProjectMember.id == member.id)
        .execution_options(populate_existing=True)
    )
    assert member is not None
    return ApiResponse(data=member_to_out(member))


@router.delete(
    "/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_member(
    project_id: int,
    user_id: int,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    project = await get_project_or_404(db, project_id)
    require_project_owner(project, current_user)

    if user_id == project.owner_id:
        raise ApiError(403, "FORBIDDEN", "项目所有者不可移除")

    member = await db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == user_id,
        )
    )
    if member is None:
        raise ApiError(404, "NOT_FOUND", "成员不存在")

    await db.delete(member)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
