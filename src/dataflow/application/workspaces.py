"""Workspace creation and membership management."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID

from dataflow.application.audit import AuditWriter
from dataflow.application.authorization import Authorization
from dataflow.domain.access import Permission, Role
from dataflow.domain.errors import Forbidden, InvalidInput, NotFound
from dataflow.domain.workspace import Membership, Page, Workspace


class WorkspaceRepository(AuditWriter, Protocol):
    async def create(self, user_id: UUID, name: str) -> Workspace: ...
    async def list_for(self, user_id: UUID, limit: int, offset: int) -> Page[Workspace]: ...
    async def members(self, workspace_id: UUID, limit: int, offset: int) -> Page[Membership]: ...
    async def add_member(self, workspace_id: UUID, email: str, role: Role) -> Membership | None: ...


WorkspaceTransaction = Callable[[], AbstractAsyncContextManager[WorkspaceRepository]]


class Workspaces:
    def __init__(self, transaction: WorkspaceTransaction, access: Authorization) -> None:
        self.transaction = transaction
        self.access = access

    async def create(self, user_id: UUID, name: str) -> Workspace:
        name = name.strip()
        if not 1 <= len(name) <= 120:
            raise InvalidInput("Workspace name must contain 1 to 120 characters")
        async with self.transaction() as repo:
            workspace = await repo.create(user_id, name)
            await repo.record(workspace.id, user_id, "workspace.created", workspace.id)
            return workspace

    async def list_for(self, user_id: UUID, limit: int, offset: int) -> Page[Workspace]:
        async with self.transaction() as repo:
            return await repo.list_for(user_id, limit, offset)

    async def members(
        self, user_id: UUID, workspace_id: UUID, limit: int, offset: int
    ) -> Page[Membership]:
        await self.access.require(user_id, workspace_id, Permission.MANAGE)
        async with self.transaction() as repo:
            return await repo.members(workspace_id, limit, offset)

    async def add_member(
        self, user_id: UUID, workspace_id: UUID, email: str, role: Role
    ) -> Membership:
        actor_role = await self.access.require(user_id, workspace_id, Permission.MANAGE)
        if role is Role.OWNER or (role is Role.ADMIN and actor_role is not Role.OWNER):
            raise Forbidden("Only an owner may grant the admin role")
        async with self.transaction() as repo:
            member = await repo.add_member(workspace_id, email.strip().lower(), role)
            if member is None:
                raise NotFound("User not found")
            await repo.record(workspace_id, user_id, "workspace.member_added", member.id)
            return member
