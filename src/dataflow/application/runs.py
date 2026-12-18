"""Durable run requests. No worker executes these records in this phase."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID, uuid4

from dataflow.application.audit import AuditWriter
from dataflow.application.authorization import Authorization
from dataflow.domain.access import Permission
from dataflow.domain.errors import InvalidInput, NotFound
from dataflow.domain.pipelines import PipelineRun, RunStatus
from dataflow.domain.workspace import Page


class RunRepository(AuditWriter, Protocol):
    async def create(
        self, run_id: UUID, workspace_id: UUID, pipeline_id: UUID, user_id: UUID, key: str
    ) -> tuple[PipelineRun, bool]: ...
    async def get(self, workspace_id: UUID, run_id: UUID) -> PipelineRun | None: ...
    async def cancel(self, workspace_id: UUID, run_id: UUID) -> tuple[PipelineRun | None, bool]: ...
    async def list(
        self,
        workspace_id: UUID,
        limit: int,
        offset: int,
        status: RunStatus | None,
        pipeline_id: UUID | None,
    ) -> Page[PipelineRun]: ...


RunTransaction = Callable[[], AbstractAsyncContextManager[RunRepository]]


class Runs:
    def __init__(self, transaction: RunTransaction, access: Authorization) -> None:
        self.transaction = transaction
        self.access = access

    async def create(
        self, user_id: UUID, workspace_id: UUID, pipeline_id: UUID, key: str
    ) -> PipelineRun:
        await self.access.require(user_id, workspace_id, Permission.WRITE)
        if (
            not 1 <= len(key) <= 128
            or not key.isascii()
            or not all(33 <= ord(char) <= 126 for char in key)
        ):
            raise InvalidInput("Idempotency-Key must contain 1 to 128 visible ASCII characters")
        async with self.transaction() as repo:
            run, created = await repo.create(uuid4(), workspace_id, pipeline_id, user_id, key)
            if created:
                await repo.record(workspace_id, user_id, "run.queued", run.id)
            return run

    async def get(self, user_id: UUID, workspace_id: UUID, run_id: UUID) -> PipelineRun:
        await self.access.require(user_id, workspace_id, Permission.READ)
        async with self.transaction() as repo:
            run = await repo.get(workspace_id, run_id)
        if run is None:
            raise NotFound("Run not found")
        return run

    async def cancel(self, user_id: UUID, workspace_id: UUID, run_id: UUID) -> PipelineRun:
        await self.access.require(user_id, workspace_id, Permission.WRITE)
        async with self.transaction() as repo:
            run, changed = await repo.cancel(workspace_id, run_id)
            if run is not None and changed:
                await repo.record(workspace_id, user_id, "run.cancelled", run.id)
        if run is None:
            raise NotFound("Run not found")
        return run

    async def list(
        self,
        user_id: UUID,
        workspace_id: UUID,
        limit: int,
        offset: int,
        status: RunStatus | None,
        pipeline_id: UUID | None,
    ) -> Page[PipelineRun]:
        await self.access.require(user_id, workspace_id, Permission.READ)
        async with self.transaction() as repo:
            return await repo.list(workspace_id, limit, offset, status, pipeline_id)
