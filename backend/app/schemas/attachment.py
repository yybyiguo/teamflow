"""Attachment schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    uploader_id: int
    file_name: str
    content_type: str
    size_bytes: int
    created_at: datetime
