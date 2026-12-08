"""FastAPI dependencies for authentication and database access."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.core.security import TokenValidationError, decode_access_token
from app.db.session import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False, description="JWT access token")

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApiError(401, "UNAUTHORIZED", "未认证或登录已过期")

    try:
        user_id, token_version = decode_access_token(credentials.credentials)
    except TokenValidationError as exc:
        raise ApiError(401, "UNAUTHORIZED", "未认证或登录已过期") from exc

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise ApiError(401, "UNAUTHORIZED", "未认证或登录已过期")
    if user.token_version != token_version:
        raise ApiError(401, "UNAUTHORIZED", "登录状态已失效，请重新登录")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
