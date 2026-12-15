"""Create in-app notifications for collaboration events."""

from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import NotificationType, TaskStatus
from app.models.notification import Notification
from app.models.task import Task
from app.models.user import User

STATUS_LABELS: dict[TaskStatus, str] = {
    TaskStatus.TODO: "待处理",
    TaskStatus.IN_PROGRESS: "进行中",
    TaskStatus.DONE: "已完成",
}


def push_notifications(
    db: AsyncSession,
    *,
    user_ids: Iterable[int | None],
    actor: User,
    notification_type: NotificationType,
    message: str,
    task: Task | None = None,
    exclude: Iterable[int] = (),
) -> None:
    """Stage notifications, skipping the actor, duplicates and excluded users."""
    skip = {actor.id, *exclude}
    seen: set[int] = set()
    for user_id in user_ids:
        if user_id is None or user_id in skip or user_id in seen:
            continue
        seen.add(user_id)
        db.add(
            Notification(
                user_id=user_id,
                actor_id=actor.id,
                type=notification_type,
                task_id=task.id if task is not None else None,
                project_id=task.project_id if task is not None else None,
                message=message[:255],
            )
        )


def notify_assigned(db: AsyncSession, task: Task, actor: User, assignee_id: int | None) -> None:
    push_notifications(
        db,
        user_ids=[assignee_id],
        actor=actor,
        notification_type=NotificationType.ASSIGNED,
        message=f"{actor.username} 把任务「{task.title}」指派给你",
        task=task,
    )


def notify_status_changed(
    db: AsyncSession, task: Task, actor: User, status: TaskStatus
) -> None:
    push_notifications(
        db,
        user_ids=[task.assignee_id, task.creator_id],
        actor=actor,
        notification_type=NotificationType.STATUS_CHANGED,
        message=(
            f"{actor.username} 将任务「{task.title}」的状态改为"
            f"「{STATUS_LABELS.get(status, str(status))}」"
        ),
        task=task,
    )


def notify_comment(
    db: AsyncSession,
    task: Task,
    actor: User,
    creator_id: int,
    exclude: Iterable[int] = (),
) -> None:
    push_notifications(
        db,
        user_ids=[creator_id],
        actor=actor,
        notification_type=NotificationType.COMMENT,
        message=f"{actor.username} 评论了你创建的任务「{task.title}」",
        task=task,
        exclude=exclude,
    )


def notify_mention(
    db: AsyncSession, task: Task, actor: User, user_ids: Iterable[int]
) -> None:
    push_notifications(
        db,
        user_ids=user_ids,
        actor=actor,
        notification_type=NotificationType.MENTION,
        message=f"{actor.username} 在任务「{task.title}」的评论中提到了你",
        task=task,
    )
