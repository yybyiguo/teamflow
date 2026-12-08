"""User directory and profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query
from sqlalchemy import or_, select

from app.api.deps import CurrentUser, DbSession
from app.models.user import User
from app.schemas.user import UserRead, UserSummary, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserSummary])
async def list_users(
    db: DbSession,
    current_user: CurrentUser,
    search: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=20, ge=1, le=50),
) -> list[User]:
    stmt = select(User).where(User.is_active.is_(True))
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(User.full_name.ilike(pattern), User.email.ilike(pattern)))
    stmt = stmt.order_by(User.full_name.asc()).limit(limit)
    return list((await db.execute(stmt)).scalars().all())


@router.patch("/me", response_model=UserRead)
async def update_me(payload: UserUpdate, db: DbSession, current_user: CurrentUser) -> User:
    data = payload.model_dump(exclude_unset=True)
    if data.get("full_name") is not None:
        current_user.full_name = data["full_name"].strip()
    if "avatar_url" in data:
        current_user.avatar_url = data["avatar_url"]
    await db.commit()
    await db.refresh(current_user)
    return current_user
