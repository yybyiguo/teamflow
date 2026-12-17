"""Application settings, loaded from environment variables and ``.env``."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "TeamFlow API"
    app_version: str = "0.2.0"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    secret_key: str = "dev-only-insecure-secret-key-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    database_url: str = f"sqlite+aiosqlite:///{(BACKEND_DIR / 'teamflow.db').as_posix()}"
    # 仅供 pytest 使用：设置后测试在 PostgreSQL 上运行，库名必须以 _test 结尾
    test_database_url: str | None = None
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    rate_limit_window_seconds: int = 60
    login_ip_rate_limit: int = 20
    login_account_rate_limit: int = 10
    register_ip_rate_limit: int = 5

    redis_url: str = "redis://localhost:6379/0"

    upload_dir: str = "uploads"
    max_upload_size_bytes: int = 10 * 1024 * 1024

    @field_validator("upload_dir", mode="after")
    @classmethod
    def anchor_upload_dir(cls, value: str) -> str:
        """Resolve relative upload paths from the backend directory."""
        path = Path(value)
        return str(path if path.is_absolute() else (BACKEND_DIR / path).resolve())

    @field_validator("database_url", mode="before")
    @classmethod
    def anchor_sqlite_path(cls, value: str) -> str:
        """Resolve relative SQLite URLs from the backend directory, not the CWD."""
        if not isinstance(value, str):
            return value
        if "://" not in value:
            return f"sqlite+aiosqlite:///{(BACKEND_DIR / value).resolve().as_posix()}"
        if not value.startswith("sqlite"):
            return value
        prefix, separator, database = value.partition("///")
        if not separator or database in ("", ":memory:") or database.startswith("/"):
            return value
        absolute_path = (BACKEND_DIR / database).resolve().as_posix()
        return f"{prefix}///{absolute_path}"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.is_production and (
            self.secret_key.startswith("dev-only") or len(self.secret_key) < 32
        ):
            raise ValueError(
                "SECRET_KEY must be a random string of at least 32 characters in production."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
