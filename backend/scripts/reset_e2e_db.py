"""Reset the Playwright E2E database before a test run.

Usage (from ``backend/``)::

    DATABASE_URL=postgresql+asyncpg://teamflow:teamflow@127.0.0.1:5432/teamflow_e2e \
        python -m scripts.reset_e2e_db

The reset is destructive (drop + recreate the ``public`` schema), so the
database name must end with ``_e2e`` to avoid touching development data.
"""

from __future__ import annotations

import asyncio
import os

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine


async def reset() -> None:
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        raise SystemExit("DATABASE_URL 未设置，无法准备 E2E 数据库")

    database = make_url(url).database or ""
    if not database.endswith("_e2e"):
        raise SystemExit(f"拒绝重置数据库 {database!r}：E2E 库名必须以 _e2e 结尾")

    engine = create_async_engine(url)
    try:
        async with engine.begin() as connection:
            await connection.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            await connection.execute(text("CREATE SCHEMA public"))
    finally:
        await engine.dispose()
    print(f"E2E database reset: {database}")


if __name__ == "__main__":
    asyncio.run(reset())
