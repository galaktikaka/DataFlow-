import unittest
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from dataflow.application.authorization import Authorization
from dataflow.domain.access import Permission, Role, permits
from dataflow.domain.errors import Forbidden, NotFound


class Memberships:
    def __init__(self) -> None:
        self.roles: dict[tuple[UUID, UUID], Role] = {}

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator["Memberships"]:
        yield self

    async def role(self, user_id: UUID, workspace_id: UUID) -> Role | None:
        return self.roles.get((user_id, workspace_id))


class AuthorizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_roles_and_tenant_isolation(self) -> None:
        repo = Memberships()
        user, workspace = uuid4(), uuid4()
        repo.roles[user, workspace] = Role.VIEWER
        access = Authorization(repo.transaction)
        self.assertEqual(await access.require(user, workspace, Permission.READ), Role.VIEWER)
        with self.assertRaises(Forbidden):
            await access.require(user, workspace, Permission.WRITE)
        with self.assertRaises(NotFound):
            await access.require(user, uuid4(), Permission.READ)
        self.assertTrue(permits(Role.EDITOR, Permission.WRITE))
        self.assertFalse(permits(Role.EDITOR, Permission.MANAGE))
        self.assertTrue(permits(Role.OWNER, Permission.MANAGE))
