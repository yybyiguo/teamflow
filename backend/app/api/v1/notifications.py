"""In-app notification list and read state."""

from __future__ import annotations

from fastapi import APIRouter, Query
from sqlalchemy import func, select, update

from app.api.deps import CurrentUser, DbSession
from app.core.errors import ApiError
from app.models.notification import Notification
from app.schemas.common import ApiResponse, PageResult
from app.schemas.notification import NotificationOut, UnreadCount

router = APIRouter(tags=["notifications"])


@router.get(
    "/notifications", response_model=ApiResponse[PageResult[NotificationOut]]
)
async def list_notifications(
    db: DbSession,
    current_user: CurrentUser,
    unread: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[PageResult[NotificationOut]]:
    filters = [Notification.user_id == current_user.id]
    if unread:
        filters.append(Notification.is_read.is_(False))

    total = await db.scalar(select(func.count(Notification.id)).where(*filters))
    notifications = (
        (
            await db.execute(
                select(Notification)
                .where(*filters)
                .order_by(Notification.created_at.desc(), Notification.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    return ApiResponse(
        data=PageResult(
            items=[
                NotificationOut.model_validate(notification)
                for notification in notifications
            ],
            total=total or 0,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/notifications/unread-count", response_model=ApiResponse[UnreadCount])
async def unread_count(
    db: DbSession, current_user: CurrentUser
) -> ApiResponse[UnreadCount]:
    count = await db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == current_user.id,
            Notification.is_read.is_(False),
        )
    )
    return ApiResponse(data=UnreadCount(count=count or 0))


@router.patch(
    "/notifications/{notification_id}/read",
    response_model=ApiResponse[NotificationOut],
)
async def mark_read(
    notification_id: int, db: DbSession, current_user: CurrentUser
) -> ApiResponse[NotificationOut]:
    notification = await db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
    )
    if notification is None:
        raise ApiError(404, "NOT_FOUND", "通知不存在")
    notification.is_read = True
    await db.commit()
    await db.refresh(notification)
    return ApiResponse(data=NotificationOut.model_validate(notification))


@router.post("/notifications/read-all", response_model=ApiResponse[UnreadCount])
async def mark_all_read(db: DbSession, current_user: CurrentUser) -> ApiResponse[UnreadCount]:
    await db.execute(
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.is_read.is_(False),
        )
        .values(is_read=True)
    )
    await db.commit()
    return ApiResponse(data=UnreadCount(count=0))
