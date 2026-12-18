"""Workspace access checks."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID

from dataflow.domain.access import Permission, Role, permits
from dataflow.domain.errors import Forbidden, NotFound


class MembershipRepository(Protocol):
    async def role(self, user_id: UUID, workspace_id: UUID) -> Role | None: ...


MembershipTransaction = Callable[[], AbstractAsyncContextManager[MembershipRepository]]


class Authorization:
    def __init__(self, transaction: MembershipTransaction) -> None:
        self.transaction = transaction

    async def require(self, user_id: UUID, workspace_id: UUID, permission: Permission) -> Role:
        async with self.transaction() as repo:
            role = await repo.role(user_id, workspace_id)
        if role is None:
            raise NotFound("Workspace not found")
        if not permits(role, permission):
            raise Forbidden("Insufficient workspace permission")
        return role
