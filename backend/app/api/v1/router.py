"""Aggregate API v1 router."""

from fastapi import APIRouter

from app.api.v1 import auth, dashboard, projects, tasks, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(projects.router)
api_router.include_router(tasks.router)
api_router.include_router(tasks.my_tasks_router)
api_router.include_router(dashboard.router)
