"""Run Alembic migrations using the configured asynchronous engine."""

import asyncio

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from dataflow.infrastructure.persistence.schema import metadata
from dataflow.infrastructure.settings import get_settings

target_metadata = metadata


def database_url() -> str:
    url = get_settings().database_url
    if not url:
        raise RuntimeError("DATAFLOW_DATABASE_URL is required for migrations")
    return url


def run_migrations(connection: object) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def online() -> None:
    engine = create_async_engine(database_url(), hide_parameters=True)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(online())
