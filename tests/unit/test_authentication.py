"""Authentication use cases with an in-memory transactional adapter."""

import asyncio
import unittest
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID

from dataflow.application.authentication import Authentication
from dataflow.domain.errors import Conflict, Unauthenticated
from dataflow.domain.identity import IssuedTokens, RefreshClaims, TokenPair, User


class MemoryIdentity:
    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}
        self.families: dict[UUID, tuple[UUID, bool]] = {}
        self.tokens: dict[str, tuple[UUID, bool]] = {}
        self.lock = asyncio.Lock()

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator["MemoryIdentity"]:
        async with self.lock:
            yield self

    async def by_email(self, email: str) -> User | None:
        return next((user for user in self.users.values() if user.email == email), None)

    async def by_id(self, user_id: UUID) -> User | None:
        return self.users.get(user_id)

    async def add_user(self, user: User) -> bool:
        if await self.by_email(user.email):
            return False
        self.users[user.id] = user
        return True

    async def add_family(
        self, user_id: UUID, family_id: UUID, token_hash: str, expires_at: datetime
    ) -> None:
        self.families[family_id] = (user_id, False)
        self.tokens[token_hash] = (family_id, False)

    async def rotate(
        self,
        claims: RefreshClaims,
        old_hash: str,
        new_hash: str,
        expires_at: datetime,
        now: datetime,
    ) -> bool:
        if self.families.get(claims.family_id) != (claims.user_id, False):
            return False
        token = self.tokens.get(old_hash)
        if token is None or token[0] != claims.family_id:
            return False
        if token[1]:
            self.families[claims.family_id] = (claims.user_id, True)
            return False
        self.tokens[old_hash] = (claims.family_id, True)
        self.tokens[new_hash] = (claims.family_id, False)
        return True


class FakePasswords:
    async def hash(self, password: str) -> str:
        return "hash:" + password

    async def verify(self, password: str, password_hash: str | None) -> bool:
        return password_hash == "hash:" + password


class FakeTokens:
    def __init__(self) -> None:
        self.claims: dict[str, RefreshClaims] = {}

    def issue(self, user_id: UUID, family_id: UUID, token_id: UUID) -> IssuedTokens:
        refresh = str(token_id)
        self.claims[refresh] = RefreshClaims(user_id, family_id, token_id)
        return IssuedTokens(
            TokenPair(str(user_id), refresh, 900), datetime.now(UTC) + timedelta(days=1)
        )

    def refresh_claims(self, token: str) -> RefreshClaims:
        if token not in self.claims:
            raise Unauthenticated("Invalid token")
        return self.claims[token]

    def access_subject(self, token: str) -> UUID:
        return UUID(token)


class AuthenticationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.repo = MemoryIdentity()
        self.auth = Authentication(self.repo.transaction, FakePasswords(), FakeTokens())
        self.user = await self.auth.register("User@example.com", "User", "long-password-123")

    async def test_duplicate_and_invalid_credentials(self) -> None:
        with self.assertRaises(Conflict):
            await self.auth.register("user@example.com", "Other", "long-password-123")
        with self.assertRaises(Unauthenticated):
            await self.auth.login("user@example.com", "wrong")
        pair = await self.auth.login("USER@example.com", "long-password-123")
        self.assertEqual(await self.auth.current_user(pair.access_token), self.user)

    async def test_replay_revokes_family(self) -> None:
        pair = await self.auth.login("user@example.com", "long-password-123")
        rotated = await self.auth.refresh(pair.refresh_token)
        with self.assertRaises(Unauthenticated):
            await self.auth.refresh(pair.refresh_token)
        with self.assertRaises(Unauthenticated):
            await self.auth.refresh(rotated.refresh_token)

    async def test_concurrent_refresh_has_one_winner(self) -> None:
        pair = await self.auth.login("user@example.com", "long-password-123")
        results = await asyncio.gather(
            self.auth.refresh(pair.refresh_token),
            self.auth.refresh(pair.refresh_token),
            return_exceptions=True,
        )
        self.assertEqual(sum(isinstance(item, TokenPair) for item in results), 1)
        self.assertEqual(sum(isinstance(item, Unauthenticated) for item in results), 1)
