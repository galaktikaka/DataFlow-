"""Dispatch persisted run requests to Airflow and read scoped analytics."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import datetime
from typing import Protocol
from uuid import UUID

from dataflow.application.authorization import Authorization
from dataflow.domain.access import Permission
from dataflow.domain.errors import InvalidInput

METRICS = frozenset(
    {"sales", "revenue", "average_order", "conversion", "returns", "activity", "popularity"}
)


class EngineeringRepository(Protocol):
    async def prepare(
        self, workspace: UUID, run: UUID, mode: str, options: dict[str, object]
    ) -> None: ...

    async def pipeline_exists(self, workspace: UUID, pipeline: UUID) -> bool: ...

    async def lineage(
        self, workspace: UUID, run: UUID, limit: int, offset: int
    ) -> list[dict[str, object]]: ...


EngineeringTransaction = Callable[[], AbstractAsyncContextManager[EngineeringRepository]]


class Dispatcher(Protocol):
    async def dispatch(self, workspace: UUID, run: UUID) -> str: ...


class Analytics(Protocol):
    async def query(
        self, metric: str, workspace: UUID, pipeline: UUID, limit: int, offset: int
    ) -> list[dict[str, object]]: ...


def validate_options(
    mode: str, batch_size: int, start: datetime | None, end: datetime | None, max_seconds: int
) -> dict[str, object]:
    if mode not in {"full", "incremental", "backfill", "stream"}:
        raise InvalidInput("Unsupported execution mode")
    if not 1 <= batch_size <= 100_000 or not 1 <= max_seconds <= 3600:
        raise InvalidInput("Invalid batch size or stream duration")
    if mode == "backfill":
        if not start or not end or not start.tzinfo or not end.tzinfo or start >= end:
            raise InvalidInput("Backfill requires an ordered timezone-aware time range")
    elif start is not None or end is not None:
        raise InvalidInput("Time range is only supported for backfill")
    return {
        "mode": mode,
        "batch_size": batch_size,
        "max_seconds": max_seconds,
        "start": start.isoformat() if start else None,
        "end": end.isoformat() if end else None,
    }


class Engineering:
    def __init__(
        self,
        transaction: EngineeringTransaction,
        access: Authorization,
        dispatcher: Dispatcher,
        analytics: Analytics,
    ) -> None:
        self.transaction = transaction
        self.access = access
        self.dispatcher = dispatcher
        self.analytics = analytics

    async def execute(
        self,
        actor: UUID,
        workspace: UUID,
        run: UUID,
        mode: str,
        batch_size: int,
        start: datetime | None,
        end: datetime | None,
        max_seconds: int,
    ) -> str:
        await self.access.require(actor, workspace, Permission.WRITE)
        options = validate_options(mode, batch_size, start, end, max_seconds)
        async with self.transaction() as repo:
            await repo.prepare(workspace, run, mode, options)
        # A failed dispatch can be retried with the identical immutable options.
        return await self.dispatcher.dispatch(workspace, run)

    async def metric(
        self, actor: UUID, workspace: UUID, pipeline: UUID, metric: str, limit: int, offset: int
    ) -> list[dict[str, object]]:
        from dataflow.domain.errors import NotFound

        await self.access.require(actor, workspace, Permission.READ)
        if metric not in METRICS or not 1 <= limit <= 100 or offset < 0:
            raise InvalidInput("Invalid analytics query")
        async with self.transaction() as repo:
            if not await repo.pipeline_exists(workspace, pipeline):
                raise NotFound("Pipeline not found")
        return await self.analytics.query(metric, workspace, pipeline, limit, offset)

    async def run_lineage(
        self, actor: UUID, workspace: UUID, run: UUID, limit: int, offset: int
    ) -> list[dict[str, object]]:
        await self.access.require(actor, workspace, Permission.READ)
        if not 1 <= limit <= 100 or offset < 0:
            raise InvalidInput("Invalid pagination")
        async with self.transaction() as repo:
            return await repo.lineage(workspace, run, limit, offset)
