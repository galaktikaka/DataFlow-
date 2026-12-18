"""Lazy asynchronous database connections."""

from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from dataflow.infrastructure.settings import get_settings


@lru_cache
def get_engine() -> AsyncEngine:
    url = get_settings().database_url
    if not url:
        raise RuntimeError("DATAFLOW_DATABASE_URL is required")
    return create_async_engine(url, pool_pre_ping=True, hide_parameters=True, connect_args={
        "timeout": 5,
        "command_timeout": 10,
    })


@lru_cache
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)
