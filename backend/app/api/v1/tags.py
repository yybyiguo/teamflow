"""Project tag CRUD endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.core.errors import ApiError
from app.models.tag import Tag
from app.schemas.common import ApiResponse
from app.schemas.tag import TagCreate, TagOut, TagUpdate
from app.services.projects import get_project_or_404, require_project_member
from app.services.tags import get_tag_context, tag_to_out

router = APIRouter(tags=["tags"])


@router.get("/projects/{project_id}/tags", response_model=ApiResponse[list[TagOut]])
async def list_tags(
    project_id: int, db: DbSession, current_user: CurrentUser
) -> ApiResponse[list[TagOut]]:
    project = await get_project_or_404(db, project_id)
    await require_project_member(db, project, current_user)

    tags = (
        (
            await db.execute(
                select(Tag)
                .where(Tag.project_id == project.id)
                .order_by(Tag.created_at.asc(), Tag.id.asc())
            )
        )
        .scalars()
        .all()
    )
    return ApiResponse(data=[tag_to_out(tag) for tag in tags])


@router.post(
    "/projects/{project_id}/tags",
    response_model=ApiResponse[TagOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_tag(
    project_id: int,
    payload: TagCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[TagOut]:
    project = await get_project_or_404(db, project_id)
    await require_project_member(db, project, current_user)

    tag = Tag(project_id=project.id, name=payload.name, color=payload.color)
    db.add(tag)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ApiError(409, "CONFLICT", "标签名称已存在") from exc

    await db.refresh(tag)
    return ApiResponse(data=tag_to_out(tag))


@router.patch("/tags/{tag_id}", response_model=ApiResponse[TagOut])
async def update_tag(
    tag_id: int,
    payload: TagUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[TagOut]:
    tag, _, _ = await get_tag_context(db, tag_id, current_user)

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if value is not None:
            setattr(tag, field, value)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ApiError(409, "CONFLICT", "标签名称已存在") from exc

    await db.refresh(tag)
    return ApiResponse(data=tag_to_out(tag))


@router.delete("/tags/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag(
    tag_id: int, db: DbSession, current_user: CurrentUser
) -> Response:
    tag, _, _ = await get_tag_context(db, tag_id, current_user)
    await db.delete(tag)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
