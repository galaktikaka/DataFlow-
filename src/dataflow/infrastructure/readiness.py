"""Bounded PostgreSQL readiness probe."""

import asyncio
from collections.abc import Awaitable, Callable

from sqlalchemy import text

DatabaseProbe = Callable[[str], Awaitable[None]]


async def probe_postgres(database_url: str) -> None:
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(
        database_url, hide_parameters=True, connect_args={"timeout": 2, "command_timeout": 2}
    )
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    finally:
        await engine.dispose()


async def readiness(
    database_url: str | None,
    probe: DatabaseProbe = probe_postgres,
) -> tuple[int, dict[str, str]]:
    if not database_url:
        return 200, {"status": "ready", "database": "not_configured"}
    try:
        async with asyncio.timeout(5):
            await probe(database_url)
    except Exception:
        return 503, {"status": "unavailable", "database": "unreachable"}
    return 200, {"status": "ready", "database": "connected"}


async def database_ready() -> tuple[int, dict[str, str]]:
    from dataflow.infrastructure.settings import get_settings

    return await readiness(get_settings().database_url)
