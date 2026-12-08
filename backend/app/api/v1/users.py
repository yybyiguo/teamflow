"""Current-user profile and password endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.core.errors import ApiError
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.user import PasswordChange, UserOut, UserUpdate
from app.services.auth import revoke_all_refresh_tokens

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=ApiResponse[UserOut])
async def read_me(current_user: CurrentUser) -> ApiResponse[UserOut]:
    return ApiResponse(data=UserOut.model_validate(current_user))


@router.patch("/me", response_model=ApiResponse[UserOut])
async def update_me(
    payload: UserUpdate, db: DbSession, current_user: CurrentUser
) -> ApiResponse[UserOut]:
    data = payload.model_dump(exclude_unset=True)

    if "username" in data and data["username"] is not None:
        username = data["username"]
        conflict = await db.scalar(
            select(User.id).where(User.username == username, User.id != current_user.id)
        )
        if conflict:
            raise ApiError(409, "CONFLICT", "用户名已被使用")
        current_user.username = username
    if "avatar_url" in data:
        current_user.avatar_url = data["avatar_url"]
    if "bio" in data:
        current_user.bio = data["bio"]

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ApiError(409, "CONFLICT", "用户名已被使用") from exc
    await db.refresh(current_user)
    return ApiResponse(data=UserOut.model_validate(current_user))


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: PasswordChange, db: DbSession, current_user: CurrentUser
) -> Response:
    if not verify_password(payload.old_password, current_user.password_hash):
        raise ApiError(400, "VALIDATION_ERROR", "旧密码不正确")
    if payload.old_password == payload.new_password:
        raise ApiError(400, "VALIDATION_ERROR", "新密码不能与旧密码相同")

    current_user.password_hash = hash_password(payload.new_password)
    current_user.token_version += 1
    await revoke_all_refresh_tokens(db, current_user.id)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
