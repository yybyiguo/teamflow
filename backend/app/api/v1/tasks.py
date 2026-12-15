"""Project task list plus task detail, update and soft delete."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Query, Response, status
from sqlalchemy import case, func, or_, select

from app.api.deps import CurrentUser, DbSession
from app.core.errors import ApiError
from app.db.base import utcnow
from app.models.enums import ActivityAction, TaskPriority, TaskStatus
from app.models.tag import TaskTag
from app.models.task import Task
from app.schemas.common import ApiResponse, PageResult
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services.activities import log_activity
from app.services.notifications import notify_assigned, notify_status_changed
from app.services.projects import get_project_or_404, require_project_member
from app.services.tags import load_tags_by_ids, replace_task_tags
from app.services.tasks import (
    ensure_assignee_is_member,
    get_task_context,
    task_to_out,
)

router = APIRouter(tags=["tasks"])

# Fields whose changes are recorded in the task activity trail.
TRACKED_FIELDS = ("title", "description", "status", "priority", "assignee_id", "due_date")

PRIORITY_RANK = case(
    (Task.priority == TaskPriority.URGENT, 4),
    (Task.priority == TaskPriority.HIGH, 3),
    (Task.priority == TaskPriority.MEDIUM, 2),
    (Task.priority == TaskPriority.LOW, 1),
    else_=0,
)


@router.get(
    "/projects/{project_id}/tasks", response_model=ApiResponse[PageResult[TaskOut]]
)
async def list_tasks(
    project_id: int,
    db: DbSession,
    current_user: CurrentUser,
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = Query(default=None),
    assignee_id: int | None = Query(default=None),
    keyword: str | None = Query(default=None, max_length=100),
    tag_ids: list[int] | None = Query(default=None),
    due_from: date | None = Query(default=None),
    due_to: date | None = Query(default=None),
    sort_by: Literal["created_at", "updated_at", "due_date", "priority"] = Query(
        default="created_at"
    ),
    order: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[PageResult[TaskOut]]:
    project = await get_project_or_404(db, project_id)
    await require_project_member(db, project, current_user)

    filters = [Task.project_id == project.id, Task.deleted_at.is_(None)]
    if task_status is not None:
        filters.append(Task.status == task_status)
    if priority is not None:
        filters.append(Task.priority == priority)
    if assignee_id is not None:
        filters.append(Task.assignee_id == assignee_id)
    if keyword:
        pattern = f"%{keyword.strip()}%"
        filters.append(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))
    if tag_ids:
        filters.append(
            Task.id.in_(select(TaskTag.task_id).where(TaskTag.tag_id.in_(set(tag_ids))))
        )
    if due_from is not None:
        filters.append(Task.due_date >= due_from)
    if due_to is not None:
        filters.append(Task.due_date <= due_to)

    total = await db.scalar(select(func.count(Task.id)).where(*filters))

    query = select(Task).where(*filters)
    if sort_by == "priority":
        sort_expression = PRIORITY_RANK
        query = query.order_by(
            sort_expression.asc() if order == "asc" else sort_expression.desc(),
            Task.created_at.desc(),
        )
    elif sort_by == "due_date":
        query = query.order_by(
            case((Task.due_date.is_(None), 1), else_=0).asc(),
            Task.due_date.asc() if order == "asc" else Task.due_date.desc(),
        )
    elif sort_by == "updated_at":
        query = query.order_by(
            Task.updated_at.asc() if order == "asc" else Task.updated_at.desc()
        )
    else:
        query = query.order_by(Task.created_at.asc() if order == "asc" else Task.created_at.desc())

    tasks = (
        (
            await db.execute(
                query.offset((page - 1) * page_size).limit(page_size)
            )
        )
        .scalars()
        .all()
    )
    return ApiResponse(
        data=PageResult(
            items=[task_to_out(task) for task in tasks],
            total=total or 0,
            page=page,
            page_size=page_size,
        )
    )


@router.post(
    "/projects/{project_id}/tasks",
    response_model=ApiResponse[TaskOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_task(
    project_id: int,
    payload: TaskCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[TaskOut]:
    project = await get_project_or_404(db, project_id)
    await require_project_member(db, project, current_user)
    await ensure_assignee_is_member(db, project.id, payload.assignee_id)
    tags = await load_tags_by_ids(db, project.id, payload.tag_ids)

    task = Task(
        project_id=project.id,
        title=payload.title,
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        assignee_id=payload.assignee_id,
        creator_id=current_user.id,
        due_date=payload.due_date,
        tags=tags,
    )
    db.add(task)
    await db.flush()
    log_activity(db, task, current_user, ActivityAction.CREATED, to_value=task.title)
    notify_assigned(db, task, current_user, task.assignee_id)
    await db.commit()
    await db.refresh(task)
    return ApiResponse(data=task_to_out(task))


@router.get("/tasks/{task_id}", response_model=ApiResponse[TaskOut])
async def get_task(
    task_id: int, db: DbSession, current_user: CurrentUser
) -> ApiResponse[TaskOut]:
    task, _, _ = await get_task_context(db, task_id, current_user)
    return ApiResponse(data=task_to_out(task))


@router.patch("/tasks/{task_id}", response_model=ApiResponse[TaskOut])
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> ApiResponse[TaskOut]:
    task, project, _ = await get_task_context(db, task_id, current_user)

    data = payload.model_dump(exclude_unset=True)
    for required in ("title", "status", "priority"):
        if required in data and data[required] is None:
            data.pop(required)
    if "assignee_id" in data:
        await ensure_assignee_is_member(db, project.id, data["assignee_id"])
    tag_ids = data.pop("tag_ids", None)
    if tag_ids is not None:
        previous_tags = {tag.id: tag for tag in task.tags}
        await replace_task_tags(db, task, tag_ids)
        current_tags = {tag.id: tag for tag in task.tags}
        for tag_id, tag in current_tags.items():
            if tag_id not in previous_tags:
                log_activity(
                    db,
                    task,
                    current_user,
                    ActivityAction.TAG_ADDED,
                    field="tags",
                    to_value=tag.name,
                )
        for tag_id, tag in previous_tags.items():
            if tag_id not in current_tags:
                log_activity(
                    db,
                    task,
                    current_user,
                    ActivityAction.TAG_REMOVED,
                    field="tags",
                    from_value=tag.name,
                )

    for field, value in data.items():
        previous = getattr(task, field)
        setattr(task, field, value)
        if field not in TRACKED_FIELDS or previous == value:
            continue
        log_activity(
            db,
            task,
            current_user,
            ActivityAction.UPDATED,
            field=field,
            from_value=previous,
            to_value=value,
        )
        if field == "status":
            notify_status_changed(db, task, current_user, value)
        elif field == "assignee_id" and value is not None:
            notify_assigned(db, task, current_user, value)
    await db.commit()
    await db.refresh(task)
    return ApiResponse(data=task_to_out(task))


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int, db: DbSession, current_user: CurrentUser
) -> Response:
    task, project, _ = await get_task_context(db, task_id, current_user)
    if task.creator_id != current_user.id and project.owner_id != current_user.id:
        raise ApiError(403, "FORBIDDEN", "仅任务创建者或项目所有者可以删除任务")

    task.deleted_at = utcnow()
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
