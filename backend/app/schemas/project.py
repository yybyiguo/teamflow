"""Project schemas."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import ProjectRole, ProjectStatus
from app.schemas.user import UserSummary

HEX_COLOR_PATTERN = r"^#[0-9a-fA-F]{6}$"


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    color: str = Field(default="#6366f1", pattern=HEX_COLOR_PATTERN)
    due_date: date | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    color: str | None = Field(default=None, pattern=HEX_COLOR_PATTERN)
    status: ProjectStatus | None = None
    due_date: date | None = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    color: str
    status: ProjectStatus
    due_date: date | None
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    role: ProjectRole
    member_count: int
    task_count: int
    completed_task_count: int


class ProjectMemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user: UserSummary
    role: ProjectRole
    joined_at: datetime


class ProjectDetail(ProjectRead):
    members: list[ProjectMemberRead]


class MemberAdd(BaseModel):
    email: EmailStr
    role: ProjectRole = ProjectRole.MEMBER


class MemberUpdate(BaseModel):
    role: ProjectRole
