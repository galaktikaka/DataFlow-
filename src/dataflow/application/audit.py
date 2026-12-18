"""Workspace audit history and request correlation."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from contextvars import ContextVar
from typing import Protocol
from uuid import UUID

from dataflow.application.authorization import Authorization
from dataflow.domain.access import Permission
from dataflow.domain.audit import AuditEntry
from dataflow.domain.workspace import Page

request_id: ContextVar[str | None] = ContextVar("audit_request_id", default=None)


class AuditWriter(Protocol):
    async def record(
        self, workspace_id: UUID, actor_id: UUID, action: str, resource_id: UUID
    ) -> None: ...


class AuditRepository(Protocol):
    async def list(
        self, workspace_id: UUID, limit: int, offset: int, action: str | None
    ) -> Page[AuditEntry]: ...


AuditTransaction = Callable[[], AbstractAsyncContextManager[AuditRepository]]


class AuditHistory:
    def __init__(self, transaction: AuditTransaction, access: Authorization) -> None:
        self.transaction = transaction
        self.access = access

    async def list(
        self, user_id: UUID, workspace_id: UUID, limit: int, offset: int, action: str | None
    ) -> Page[AuditEntry]:
        await self.access.require(user_id, workspace_id, Permission.MANAGE)
        async with self.transaction() as repo:
            return await repo.list(workspace_id, limit, offset, action)
