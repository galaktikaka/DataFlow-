import unittest
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID, uuid4

from dataflow.application.authorization import Authorization
from dataflow.application.workspaces import Workspaces
from dataflow.domain.access import Role
from dataflow.domain.errors import Forbidden
from dataflow.domain.workspace import Membership, Page, Workspace


class WorkspaceStore:
    async def record(self, *args: object) -> None:
        return None

    def __init__(self) -> None:
        self.roles: dict[tuple[UUID, UUID], Role] = {}

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator["WorkspaceStore"]:
        yield self

    async def role(self, user_id: UUID, workspace_id: UUID) -> Role | None:
        return self.roles.get((user_id, workspace_id))

    async def create(self, user_id: UUID, name: str) -> Workspace:
        workspace = Workspace(uuid4(), name, datetime.now(UTC))
        self.roles[user_id, workspace.id] = Role.OWNER
        return workspace

    async def list_for(self, user_id: UUID, limit: int, offset: int) -> Page[Workspace]:
        return Page((), 0, limit, offset)

    async def members(self, workspace_id: UUID, limit: int, offset: int) -> Page[Membership]:
        return Page((), 0, limit, offset)

    async def add_member(self, workspace_id: UUID, email: str, role: Role) -> Membership:
        return Membership(uuid4(), uuid4(), role)


class WorkspaceTests(unittest.IsolatedAsyncioTestCase):
    async def test_admin_cannot_grant_admin(self) -> None:
        store = WorkspaceStore()
        owner, admin = uuid4(), uuid4()
        service = Workspaces(store.transaction, Authorization(store.transaction))
        workspace = await service.create(owner, " Workspace ")
        self.assertEqual(workspace.name, "Workspace")
        store.roles[admin, workspace.id] = Role.ADMIN
        with self.assertRaises(Forbidden):
            await service.add_member(admin, workspace.id, "user@example.com", Role.ADMIN)
        member = await service.add_member(owner, workspace.id, "user@example.com", Role.ADMIN)
        self.assertEqual(member.role, Role.ADMIN)
