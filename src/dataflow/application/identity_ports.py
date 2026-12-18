"""Identity persistence and security capabilities."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import datetime
from typing import Protocol
from uuid import UUID

from dataflow.domain.identity import IssuedTokens, RefreshClaims, User


class IdentityRepository(Protocol):
    async def by_email(self, email: str) -> User | None: ...
    async def by_id(self, user_id: UUID) -> User | None: ...
    async def add_user(self, user: User) -> bool: ...
    async def rename(self, user_id: UUID, name: str) -> User | None: ...
    async def add_family(
        self, user_id: UUID, family_id: UUID, token_hash: str, expires_at: datetime
    ) -> None: ...
    async def rotate(
        self,
        claims: RefreshClaims,
        old_hash: str,
        new_hash: str,
        expires_at: datetime,
        now: datetime,
    ) -> bool: ...


IdentityTransaction = Callable[[], AbstractAsyncContextManager[IdentityRepository]]


class Passwords(Protocol):
    async def hash(self, password: str) -> str: ...
    async def verify(self, password: str, password_hash: str | None) -> bool: ...


class Tokens(Protocol):
    def issue(self, user_id: UUID, family_id: UUID, token_id: UUID) -> IssuedTokens: ...
    def refresh_claims(self, token: str) -> RefreshClaims: ...
    def access_subject(self, token: str) -> UUID: ...
