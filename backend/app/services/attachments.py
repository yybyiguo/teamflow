"""Local-disk storage for task attachments."""

from __future__ import annotations

import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import ApiError
from app.models.attachment import Attachment
from app.schemas.attachment import AttachmentOut

ALLOWED_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".pdf",
    ".docx",
    ".xlsx",
    ".pptx",
    ".txt",
    ".zip",
}
MAX_FILE_NAME_LENGTH = 255
CHUNK_SIZE = 1024 * 1024


def attachment_root() -> Path:
    root = Path(settings.upload_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def safe_file_name(raw: str | None) -> str:
    """Keep only the base name so uploads cannot escape their directory."""
    name = Path(raw or "").name.strip()
    if not name:
        raise ApiError(400, "VALIDATION_ERROR", "文件名不能为空")
    return name[:MAX_FILE_NAME_LENGTH]


def validate_extension(file_name: str) -> str:
    suffix = Path(file_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            f"不支持的文件类型，仅允许：{', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    return suffix


async def save_upload(
    task_id: int, upload: UploadFile
) -> tuple[str, str, int, str]:
    """Persist the upload.

    Returns ``(stored_path, file_name, size_bytes, content_type)``.
    """
    file_name = safe_file_name(upload.filename)
    suffix = validate_extension(file_name)
    declared_type = upload.content_type

    target_dir = attachment_root() / "tasks" / str(task_id)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{uuid4().hex}{suffix}"

    size = 0
    try:
        with target.open("wb") as sink:
            while chunk := await upload.read(CHUNK_SIZE):
                size += len(chunk)
                if size > settings.max_upload_size_bytes:
                    raise ApiError(
                        400,
                        "VALIDATION_ERROR",
                        f"文件大小超过限制（{settings.max_upload_size_bytes // (1024 * 1024)}MB）",
                    )
                sink.write(chunk)
    except ApiError:
        delete_file(target)
        raise
    finally:
        await upload.close()

    if size == 0:
        delete_file(target)
        raise ApiError(
            400,
            "VALIDATION_ERROR",
            "文件内容为空，请确认文件已完整下载到本地后重试",
        )

    content_type = (
        declared_type
        or mimetypes.guess_type(file_name)[0]
        or "application/octet-stream"
    )
    stored_path = target.relative_to(attachment_root()).as_posix()
    return stored_path, file_name, size, content_type[:100]


def delete_file(path: Path) -> None:
    path.unlink(missing_ok=True)


def resolve_path(stored_path: str) -> Path:
    root = attachment_root()
    resolved = (root / stored_path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ApiError(404, "NOT_FOUND", "附件不存在")
    return resolved


def attachment_to_out(attachment: Attachment) -> AttachmentOut:
    return AttachmentOut.model_validate(attachment)


async def remove_attachment(db: AsyncSession, attachment: Attachment) -> None:
    delete_file(resolve_path(attachment.stored_path))
    await db.delete(attachment)
