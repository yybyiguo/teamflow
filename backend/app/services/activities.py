"""Append task activity records and serialize them for the API."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.activity import TaskActivity
from app.models.enums import ActivityAction
from app.models.task import Task
from app.models.user import User
from app.schemas.comment import ActivityOut

MAX_VALUE_LENGTH = 255


def stringify_value(value: object | None) -> str | None:
    """Turn a column value into a short, human readable snapshot."""
    if value is None:
        return None
    if isinstance(value, datetime):
        text = value.isoformat(sep=" ", timespec="minutes")
    elif isinstance(value, date):
        text = value.isoformat()
    elif isinstance(value, str):
        text = value
    else:
        text = str(value)
    return text[:MAX_VALUE_LENGTH]


def activity_to_out(activity: TaskActivity, actor_username: str | None) -> ActivityOut:
    return ActivityOut(
        id=activity.id,
        task_id=activity.task_id,
        actor_id=activity.actor_id,
        actor_username=actor_username,
        action=activity.action,
        field=activity.field,
        from_value=activity.from_value,
        to_value=activity.to_value,
        created_at=activity.created_at,
    )


def log_activity(
    db: AsyncSession,
    task: Task,
    actor: User,
    action: ActivityAction,
    *,
    field: str | None = None,
    from_value: object | None = None,
    to_value: object | None = None,
) -> TaskActivity:
    """Stage an activity row; the caller owns the commit."""
    activity = TaskActivity(
        task_id=task.id,
        actor_id=actor.id,
        action=action,
        field=field,
        from_value=stringify_value(from_value),
        to_value=stringify_value(to_value),
    )
    db.add(activity)
    return activity
