"""Aggregate API v1 router."""

from fastapi import APIRouter

from app.api.v1 import (
    attachments,
    auth,
    comments,
    dashboard,
    notifications,
    projects,
    tags,
    tasks,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(projects.router)
api_router.include_router(tasks.router)
api_router.include_router(comments.router)
api_router.include_router(attachments.router)
api_router.include_router(notifications.router)
api_router.include_router(tags.router)
api_router.include_router(dashboard.router)
