import unittest
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from uuid import UUID, uuid4

from dataflow.application.users import Users
from dataflow.domain.errors import InvalidInput, NotFound
from dataflow.domain.identity import User


class Profiles:
    def __init__(self) -> None:
        self.user = User(uuid4(), "user@example.com", "User", "hash")

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator["Profiles"]:
        yield self

    async def rename(self, user_id: UUID, name: str) -> User | None:
        if user_id != self.user.id:
            return None
        self.user = replace(self.user, display_name=name)
        return self.user


class UsersTests(unittest.IsolatedAsyncioTestCase):
    async def test_update_validates_and_scopes_profile(self) -> None:
        profiles = Profiles()
        users = Users(profiles.transaction)
        result = await users.rename(profiles.user.id, " New name ")
        self.assertEqual(result.display_name, "New name")
        with self.assertRaises(InvalidInput):
            await users.rename(profiles.user.id, "  ")
        with self.assertRaises(NotFound):
            await users.rename(uuid4(), "Other")
