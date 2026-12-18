"""Workspace-scoped pipeline definitions."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID, uuid4

from dataflow.application.audit import AuditWriter
from dataflow.application.authorization import Authorization
from dataflow.domain.access import Permission
from dataflow.domain.errors import InvalidInput, NotFound
from dataflow.domain.pipelines import Pipeline
from dataflow.domain.workspace import Page


class PipelineRepository(AuditWriter, Protocol):
    async def create(
        self, pipeline_id: UUID, workspace_id: UUID, name: str, source_id: UUID
    ) -> Pipeline: ...
    async def get(self, workspace_id: UUID, pipeline_id: UUID) -> Pipeline | None: ...
    async def list(
        self, workspace_id: UUID, limit: int, offset: int, name: str | None
    ) -> Page[Pipeline]: ...


PipelineTransaction = Callable[[], AbstractAsyncContextManager[PipelineRepository]]


class Pipelines:
    def __init__(self, transaction: PipelineTransaction, access: Authorization) -> None:
        self.transaction = transaction
        self.access = access

    async def create(
        self, user_id: UUID, workspace_id: UUID, name: str, source_id: UUID
    ) -> Pipeline:
        await self.access.require(user_id, workspace_id, Permission.WRITE)
        name = name.strip()
        if not 1 <= len(name) <= 120:
            raise InvalidInput("Pipeline name must contain 1 to 120 characters")
        async with self.transaction() as repo:
            pipeline = await repo.create(uuid4(), workspace_id, name, source_id)
            await repo.record(workspace_id, user_id, "pipeline.created", pipeline.id)
            return pipeline

    async def get(self, user_id: UUID, workspace_id: UUID, pipeline_id: UUID) -> Pipeline:
        await self.access.require(user_id, workspace_id, Permission.READ)
        async with self.transaction() as repo:
            row = await repo.get(workspace_id, pipeline_id)
        if row is None:
            raise NotFound("Pipeline not found")
        return row

    async def list(
        self, user_id: UUID, workspace_id: UUID, limit: int, offset: int, name: str | None
    ) -> Page[Pipeline]:
        await self.access.require(user_id, workspace_id, Permission.READ)
        async with self.transaction() as repo:
            return await repo.list(workspace_id, limit, offset, name)
