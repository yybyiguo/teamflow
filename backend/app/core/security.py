"""bcrypt password hashing and JWT access tokens."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings

ALGORITHM = settings.algorithm
_BCRYPT_ROUNDS = 12


class TokenValidationError(Exception):
    """Raised when an access token is malformed, expired or of the wrong type."""


def hash_password(password: str) -> str:
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    ).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (TypeError, ValueError):
        return False


# Equalize the work factor when the login account does not exist.
_DUMMY_HASH = hash_password("teamflow-dummy-password")


def verify_dummy_password(password: str) -> None:
    verify_password(password, _DUMMY_HASH)


def create_access_token(user_id: int, token_version: int) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "ver": token_version,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> tuple[int, int]:
    """Return ``(user_id, token_version)`` or raise TokenValidationError."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError as exc:
        raise TokenValidationError("Token is invalid or expired") from exc

    if payload.get("type") != "access":
        raise TokenValidationError("Unexpected token type")

    try:
        return int(payload["sub"]), int(payload["ver"])
    except (KeyError, TypeError, ValueError) as exc:
        raise TokenValidationError("Token payload is invalid") from exc


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def refresh_token_expiry() -> datetime:
    from app.db.base import utcnow

    return utcnow() + timedelta(days=settings.refresh_token_expire_days)
