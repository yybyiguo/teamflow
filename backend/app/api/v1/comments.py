"""Task comment threads and the task activity timeline."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response, status
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession
from app.core.errors import ApiError
from app.models.activity import TaskActivity
from app.models.comment import TaskComment
from app.models.enums import ActivityAction
from app.models.user import User
from app.schemas.comment import ActivityOut, CommentCreate, CommentOut
from app.schemas.common import ApiResponse, PageResult
from app.services.activities import activity_to_out, log_activity
from app.services.comments import (
    build_comment,
    comment_to_out,
    get_comment_or_404,
    resolve_mentions,
)
from app.services.notifications import notify_comment, notify_mention
from app.services.tasks import get_task_context

router = APIRouter(tags=["comments"])


@router.get(
    "/tasks/{task_id}/comments",
    response_model=ApiResponse[PageResult[CommentOut]],
)
async def list_comments(
    task_id: int,
    db: DbSession,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> ApiResponse[PageResult[CommentOut]]:
    task, _, _ = await get_task_context(db, task_id, current_user)

    total = await db.scalar(
        select(func.count(TaskComment.id)).where(TaskComment.task_id == task.id)
    )
    comments = (
        (
            await db.execute(
                select(TaskComment)
                .where(TaskComment.task_id == task.id)
                .order_by(TaskComment.created_at.asc(), TaskComment.id.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    return ApiResponse(
        data=PageResult(
            items=[comment_to_out(comment) for comment in comments],
            total=total or 0,
            page=page,
            page_size=page_size,
        )
    )


@router.post(
    "/tasks/{task_id}/comments",
    response_model=ApiResponse[CommentOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_comment(
    task_id: int,
    payload: CommentCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[CommentOut]:
    task, project, _ = await get_task_context(db, task_id, current_user)
    mentioned = await resolve_mentions(db, project.id, payload.body)

    comment = build_comment(task.id, current_user, payload.body, mentioned)
    db.add(comment)
    await db.flush()
    log_activity(db, task, current_user, ActivityAction.COMMENTED)
    mentioned_ids = [user.id for user in mentioned]
    notify_mention(db, task, current_user, mentioned_ids)
    notify_comment(db, task, current_user, task.creator_id, exclude=mentioned_ids)
    await db.commit()

    created = await get_comment_or_404(db, comment.id)
    return ApiResponse(data=comment_to_out(created))


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: int, db: DbSession, current_user: CurrentUser
) -> Response:
    comment = await get_comment_or_404(db, comment_id)
    _, project, _ = await get_task_context(db, comment.task_id, current_user)
    if comment.author_id != current_user.id and project.owner_id != current_user.id:
        raise ApiError(403, "FORBIDDEN", "仅评论作者或项目所有者可以删除评论")

    await db.delete(comment)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/tasks/{task_id}/activities",
    response_model=ApiResponse[PageResult[ActivityOut]],
)
async def list_activities(
    task_id: int,
    db: DbSession,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> ApiResponse[PageResult[ActivityOut]]:
    task, _, _ = await get_task_context(db, task_id, current_user)

    total = await db.scalar(
        select(func.count(TaskActivity.id)).where(TaskActivity.task_id == task.id)
    )
    rows = (
        await db.execute(
            select(TaskActivity, User.username)
            .outerjoin(User, User.id == TaskActivity.actor_id)
            .where(TaskActivity.task_id == task.id)
            .order_by(TaskActivity.created_at.desc(), TaskActivity.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return ApiResponse(
        data=PageResult(
            items=[activity_to_out(activity, username) for activity, username in rows],
            total=total or 0,
            page=page,
            page_size=page_size,
        )
    )
