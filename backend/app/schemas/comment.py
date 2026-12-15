"""Task comment and activity-trail schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import ActivityAction


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)

    @field_validator("body")
    @classmethod
    def normalize_body(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("评论内容不能为空")
        return stripped


class CommentUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    avatar_url: str | None = None


class CommentOut(BaseModel):
    id: int
    task_id: int
    body: str
    author: CommentUser
    mentions: list[CommentUser] = Field(default_factory=list)
    created_at: datetime


class ActivityOut(BaseModel):
    id: int
    task_id: int
    actor_id: int | None
    actor_username: str | None
    action: ActivityAction
    field: str | None
    from_value: str | None
    to_value: str | None
    created_at: datetime
