"""Authentication endpoints: register, login, refresh and logout."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.core.errors import ApiError
from app.core.ratelimit import (
    login_account_limiter,
    login_ip_limiter,
    register_ip_limiter,
)
from app.core.security import (
    hash_password,
    hash_refresh_token,
    verify_dummy_password,
    verify_password,
)
from app.db.base import utcnow
from app.models.user import RefreshToken, User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
)
from app.schemas.common import ApiResponse
from app.schemas.user import UserOut
from app.services.auth import issue_token_pair, revoke_all_refresh_tokens

router = APIRouter(prefix="/auth", tags=["auth"])


def client_ip(request: Request) -> str | None:
    """返回真实客户端 IP。

    项目部署在反向代理之后，``request.client.host`` 拿到的是代理地址，
    因此优先读取 ``X-Forwarded-For``。nginx 侧使用
    ``proxy_set_header X-Forwarded-For $remote_addr`` 覆盖写入真实客户端 IP，
    该头只有一段，取最左侧即为客户端地址。
    没有该请求头时（直连、测试环境）回退到直连 IP。
    """
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        candidate = forwarded.split(",")[0].strip()
        if candidate:
            return candidate
    return request.client.host if request.client else None


@router.post(
    "/register",
    response_model=ApiResponse[AuthResponse],
    status_code=status.HTTP_201_CREATED,
)
async def register(
    request: Request,
    payload: RegisterRequest,
    db: DbSession,
) -> ApiResponse[AuthResponse]:
    ip = client_ip(request)
    if ip is not None and not await register_ip_limiter.allow(f"ip:{ip}"):
        raise ApiError(429, "RATE_LIMITED", "注册请求过于频繁，请稍后再试")

    email = payload.email.lower()
    existing = await db.scalar(
        select(User.id).where(or_(User.email == email, User.username == payload.username))
    )
    if existing:
        raise ApiError(409, "CONFLICT", "邮箱或用户名已被使用")

    user = User(
        email=email,
        username=payload.username,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        await db.flush()
        pair = await issue_token_pair(db, user)
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ApiError(409, "CONFLICT", "邮箱或用户名已被使用") from exc

    return ApiResponse(
        data=AuthResponse(
            **pair.model_dump(),
            user=UserOut.model_validate(user),
        )
    )


@router.post("/login", response_model=ApiResponse[AuthResponse])
async def login(
    request: Request,
    payload: LoginRequest,
    db: DbSession,
) -> ApiResponse[AuthResponse]:
    ip = client_ip(request)
    if ip is not None and not await login_ip_limiter.allow(f"ip:{ip}"):
        raise ApiError(429, "RATE_LIMITED", "登录尝试过于频繁，请稍后再试")

    identifier = payload.login.strip()
    if not await login_account_limiter.allow(f"account:{identifier.lower()}"):
        raise ApiError(429, "RATE_LIMITED", "该账号登录尝试过于频繁，请稍后再试")

    user = await db.scalar(
        select(User).where(
            or_(User.email == identifier.lower(), User.username == identifier)
        )
    )
    if user is None:
        verify_dummy_password(payload.password)
        raise ApiError(401, "INVALID_CREDENTIALS", "邮箱或密码错误")
    if not verify_password(payload.password, user.password_hash):
        raise ApiError(401, "INVALID_CREDENTIALS", "邮箱或密码错误")
    if not user.is_active:
        raise ApiError(403, "FORBIDDEN", "账号已被停用")

    pair = await issue_token_pair(db, user)
    await db.commit()
    return ApiResponse(
        data=AuthResponse(
            **pair.model_dump(),
            user=UserOut.model_validate(user),
        )
    )


@router.post("/refresh", response_model=ApiResponse[TokenPair])
async def refresh(payload: RefreshRequest, db: DbSession) -> ApiResponse[TokenPair]:
    record = await db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(payload.refresh_token),
            RefreshToken.revoked.is_(False),
        )
    )
    if record is None or record.expires_at <= utcnow():
        raise ApiError(401, "UNAUTHORIZED", "刷新令牌无效或已过期")

    user = await db.get(User, record.user_id)
    if user is None or not user.is_active:
        raise ApiError(401, "UNAUTHORIZED", "刷新令牌无效或已过期")

    record.revoked = True
    pair = await issue_token_pair(db, user)
    await db.commit()
    return ApiResponse(data=pair)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    db: DbSession,
    current_user: CurrentUser,
    payload: LogoutRequest | None = None,
) -> Response:
    if payload is None:
        # Logout without a specific token revokes every active session.
        await revoke_all_refresh_tokens(db, current_user.id)
        await db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    record = await db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(payload.refresh_token),
            RefreshToken.user_id == current_user.id,
            RefreshToken.revoked.is_(False),
        )
    )
    if record is not None:
        record.revoked = True
        await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
