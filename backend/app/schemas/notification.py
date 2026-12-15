"""Notification schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import NotificationType


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: NotificationType
    task_id: int | None
    project_id: int | None
    message: str
    is_read: bool
    created_at: datetime


class UnreadCount(BaseModel):
    count: int
