"""Password hashing, JWT creation/validation and refresh-cookie helpers."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Response
from pwdlib import PasswordHash

from app.core.config import settings

ALGORITHM = settings.algorithm
REFRESH_COOKIE_NAME = "teamflow_refresh"

_password_hash = PasswordHash.recommended()
# A pre-computed hash lets unknown-email logins still spend time verifying.
_DUMMY_HASH = _password_hash.hash("teamflow-dummy-password")


class TokenValidationError(Exception):
    """Raised when a JWT is expired, malformed or of the wrong type."""


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return _password_hash.verify(password, hashed_password)
    except Exception:  # malformed hash in the database
        return False


def verify_dummy_password(password: str) -> None:
    """Constant-ish work factor for login attempts against unknown accounts."""
    _password_hash.verify(password, _DUMMY_HASH)


def _create_token(subject: uuid.UUID, token_type: str, expires_delta: timedelta) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(subject),
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def create_access_token(user_id: uuid.UUID) -> str:
    return _create_token(
        user_id,
        "access",
        timedelta(minutes=settings.access_token_expire_minutes),
    )


def create_refresh_token(user_id: uuid.UUID) -> str:
    return _create_token(
        user_id,
        "refresh",
        timedelta(days=settings.refresh_token_expire_days),
    )


def decode_token(token: str, expected_type: str) -> uuid.UUID:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError as exc:
        raise TokenValidationError("Token is invalid or expired") from exc

    if payload.get("type") != expected_type:
        raise TokenValidationError("Unexpected token type")

    try:
        return uuid.UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise TokenValidationError("Token subject is invalid") from exc


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        domain=settings.cookie_domain,
        path=settings.refresh_cookie_path,
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        domain=settings.cookie_domain,
        path=settings.refresh_cookie_path,
    )
