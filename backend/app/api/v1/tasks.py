"""Task endpoints inside a project, plus a cross-project "my tasks" view."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import joinedload

from app.api.deps import CurrentUser, DbSession
from app.models.enums import TaskPriority, TaskStatus
from app.models.project import ProjectMember
from app.models.task import Task
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services.projects import (
    ensure_assignee_is_member,
    get_project_for_user,
    task_to_read,
)

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])
my_tasks_router = APIRouter(prefix="/tasks", tags=["tasks"])


async def _load_task(db: DbSession, task_id: uuid.UUID) -> Task:
    stmt = (
        select(Task)
        .where(Task.id == task_id)
        .options(joinedload(Task.assignee), joinedload(Task.created_by))
        .execution_options(populate_existing=True)
    )
    return (await db.execute(stmt)).scalars().unique().one()


@router.get("", response_model=list[TaskRead])
async def list_tasks(
    project_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = Query(default=None),
    assignee_id: uuid.UUID | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
) -> list[TaskRead]:
    project, _ = await get_project_for_user(db, project_id, current_user)
    filters = [Task.project_id == project.id]
    if task_status:
        filters.append(Task.status == task_status)
    if priority:
        filters.append(Task.priority == priority)
    if assignee_id:
        filters.append(Task.assignee_id == assignee_id)
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))

    stmt = select(Task).where(*filters).order_by(Task.created_at.desc())
    tasks = (await db.execute(stmt)).scalars().unique().all()
    return [task_to_read(task, project.name) for task in tasks]


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    project_id: uuid.UUID,
    payload: TaskCreate,
    db: DbSession,
    current_user: CurrentUser,
) -> TaskRead:
    project, _ = await get_project_for_user(db, project_id, current_user)
    ensure_assignee_is_member(project, payload.assignee_id)

    task = Task(
        project_id=project.id,
        title=payload.title.strip(),
        description=payload.description,
        status=payload.status,
        priority=payload.priority,
        assignee_id=payload.assignee_id,
        due_date=payload.due_date,
        created_by_id=current_user.id,
    )
    db.add(task)
    await db.commit()
    task = await _load_task(db, task.id)
    return task_to_read(task, project.name)


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    project_id: uuid.UUID,
    task_id: uuid.UUID,
    payload: TaskUpdate,
    db: DbSession,
    current_user: CurrentUser,
) -> TaskRead:
    project, _ = await get_project_for_user(db, project_id, current_user)
    task = await db.scalar(select(Task).where(Task.id == task_id, Task.project_id == project.id))
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")

    data = payload.model_dump(exclude_unset=True)
    for required in ("title", "status", "priority"):
        if required in data and data[required] is None:
            data.pop(required)
    if "assignee_id" in data:
        ensure_assignee_is_member(project, data["assignee_id"])
    if "title" in data:
        data["title"] = data["title"].strip()

    for field, value in data.items():
        setattr(task, field, value)
    await db.commit()
    task = await _load_task(db, task.id)
    return task_to_read(task, project.name)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    project_id: uuid.UUID,
    task_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
) -> Response:
    project, _ = await get_project_for_user(db, project_id, current_user)
    task = await db.scalar(select(Task).where(Task.id == task_id, Task.project_id == project.id))
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    await db.delete(task)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@my_tasks_router.get("/mine", response_model=list[TaskRead])
async def list_my_tasks(
    db: DbSession,
    current_user: CurrentUser,
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[TaskRead]:
    filters = [Task.assignee_id == current_user.id]
    if task_status:
        filters.append(Task.status == task_status)
    stmt = (
        select(Task)
        .join(
            ProjectMember,
            and_(
                ProjectMember.project_id == Task.project_id,
                ProjectMember.user_id == current_user.id,
            ),
        )
        .where(*filters)
        .options(joinedload(Task.project))
        .order_by(Task.due_date.is_(None), Task.due_date.asc(), Task.created_at.desc())
        .limit(limit)
    )
    tasks = (await db.execute(stmt)).scalars().unique().all()
    return [task_to_read(task, task.project.name) for task in tasks]
