"""Argon2 password hashing outside the event loop."""

import asyncio
import secrets
from functools import lru_cache

from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()


@lru_cache
def _dummy_hash() -> str:
    return _hasher.hash(secrets.token_urlsafe(32))


class ArgonPasswords:
    async def hash(self, password: str) -> str:
        return await asyncio.to_thread(_hasher.hash, password)

    async def verify(self, password: str, password_hash: str | None) -> bool:
        def check() -> bool:
            try:
                result = _hasher.verify(password, password_hash or _dummy_hash())
            except (ValueError, TypeError):
                return False
            return result and password_hash is not None

        return await asyncio.to_thread(check)
