"""Task attachment upload, listing, download and deletion."""

from __future__ import annotations

from fastapi import APIRouter, File, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.errors import ApiError
from app.models.attachment import Attachment
from app.models.enums import ActivityAction
from app.schemas.attachment import AttachmentOut
from app.schemas.common import ApiResponse
from app.services.activities import log_activity
from app.services.attachments import (
    attachment_to_out,
    remove_attachment,
    resolve_path,
    save_upload,
)
from app.services.tasks import get_task_context

router = APIRouter(tags=["attachments"])


@router.get(
    "/tasks/{task_id}/attachments",
    response_model=ApiResponse[list[AttachmentOut]],
)
async def list_attachments(
    task_id: int, db: DbSession, current_user: CurrentUser
) -> ApiResponse[list[AttachmentOut]]:
    task, _, _ = await get_task_context(db, task_id, current_user)
    attachments = (
        (
            await db.execute(
                select(Attachment)
                .where(Attachment.task_id == task.id)
                .order_by(Attachment.created_at.asc(), Attachment.id.asc())
            )
        )
        .scalars()
        .all()
    )
    return ApiResponse(data=[attachment_to_out(item) for item in attachments])


@router.post(
    "/tasks/{task_id}/attachments",
    response_model=ApiResponse[AttachmentOut],
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    task_id: int,
    db: DbSession,
    current_user: CurrentUser,
    file: UploadFile = File(...),
) -> ApiResponse[AttachmentOut]:
    task, _, _ = await get_task_context(db, task_id, current_user)
    stored_path, file_name, size, content_type = await save_upload(task.id, file)

    attachment = Attachment(
        task_id=task.id,
        uploader_id=current_user.id,
        file_name=file_name,
        stored_path=stored_path,
        content_type=content_type,
        size_bytes=size,
    )
    db.add(attachment)
    await db.flush()
    log_activity(
        db, task, current_user, ActivityAction.ATTACHMENT_ADDED, to_value=file_name
    )
    await db.commit()
    await db.refresh(attachment)
    return ApiResponse(data=attachment_to_out(attachment))


@router.get("/attachments/{attachment_id}/download")
async def download_attachment(
    attachment_id: int, db: DbSession, current_user: CurrentUser
) -> FileResponse:
    attachment = await db.get(Attachment, attachment_id)
    if attachment is None:
        raise ApiError(404, "NOT_FOUND", "附件不存在")
    await get_task_context(db, attachment.task_id, current_user)

    path = resolve_path(attachment.stored_path)
    if not path.is_file():
        raise ApiError(404, "NOT_FOUND", "附件文件已丢失")
    return FileResponse(
        path,
        media_type=attachment.content_type,
        filename=attachment.file_name,
        content_disposition_type="attachment",
    )


@router.delete("/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attachment(
    attachment_id: int, db: DbSession, current_user: CurrentUser
) -> Response:
    attachment = await db.get(Attachment, attachment_id)
    if attachment is None:
        raise ApiError(404, "NOT_FOUND", "附件不存在")

    task, project, _ = await get_task_context(db, attachment.task_id, current_user)
    if attachment.uploader_id != current_user.id and project.owner_id != current_user.id:
        raise ApiError(403, "FORBIDDEN", "仅上传者或项目所有者可以删除附件")

    file_name = attachment.file_name
    await remove_attachment(db, attachment)
    log_activity(
        db, task, current_user, ActivityAction.ATTACHMENT_REMOVED, from_value=file_name
    )
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
