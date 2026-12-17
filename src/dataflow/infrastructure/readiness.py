"""Bounded PostgreSQL readiness probe."""

import asyncio
from collections.abc import Awaitable, Callable

DatabaseProbe = Callable[[str], Awaitable[None]]


async def probe_postgres(database_url: str) -> None:
    """Check that PostgreSQL can execute a query."""
    import asyncpg

    connection = await asyncpg.connect(database_url, timeout=2)
    try:
        await connection.execute("SELECT 1", timeout=2)
    finally:
        await connection.close(timeout=2)


async def readiness(
    database_url: str | None,
    probe: DatabaseProbe = probe_postgres,
) -> tuple[int, dict[str, str]]:
    """Return a safe readiness response without exposing connection details."""
    if not database_url:
        return 200, {"status": "ready", "database": "not_configured"}
    try:
        async with asyncio.timeout(5):
            await probe(database_url)
    except Exception:
        return 503, {"status": "unavailable", "database": "unreachable"}
    return 200, {"status": "ready", "database": "connected"}
