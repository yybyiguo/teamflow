"""Project and membership schemas."""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.enums import MemberRole, ProjectStatus

KEY_PATTERN = re.compile(r"^[A-Z0-9-]+$")


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    key: str = Field(min_length=1, max_length=20)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("key")
    @classmethod
    def normalize_key(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not KEY_PATTERN.fullmatch(normalized):
            raise ValueError("项目 key 只能包含大写字母、数字和中划线")
        return normalized


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    key: str
    description: str | None
    owner_id: int
    status: ProjectStatus
    created_at: datetime
    updated_at: datetime
    member_count: int
    task_count: int
    done_task_count: int


class ProjectMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    username: str
    email: EmailStr
    role: MemberRole
    joined_at: datetime


class MemberAdd(BaseModel):
    email: EmailStr | None = None
    username: str | None = Field(default=None, min_length=3, max_length=50)

    @model_validator(mode="after")
    def exactly_one_identifier(self) -> MemberAdd:
        if (self.email is None) == (self.username is None):
            raise ValueError("email 和 username 必须且只能提供一个")
        return self


class ProjectSummaryItem(BaseModel):
    project_id: int
    name: str
    total: int
    done: int
    completion_rate: float


class ProjectsSummary(BaseModel):
    items: list[ProjectSummaryItem]
