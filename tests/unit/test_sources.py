import unittest
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from dataflow.application.sources import Sources
from dataflow.domain.errors import InvalidInput
from dataflow.domain.sources import DataSource


class Access:
    async def require(self, *args: object) -> None:
        return None


class Connector:
    kind = "test"
    config_fields = frozenset({"path"})
    credential_fields = frozenset({"password"})

    async def validate(self, config: dict[str, object], credentials: dict[str, object]) -> None:
        return None

    async def preview(
        self, config: dict[str, object], credentials: dict[str, object], limit: int
    ) -> list[dict[str, object]]:
        return []


class Registry:
    def get(self, kind: str) -> Connector:
        return Connector()

    def kinds(self) -> tuple[str, ...]:
        return ("test",)


class Cipher:
    def encrypt(self, plaintext: str) -> str:
        return "encrypted"

    def decrypt(self, ciphertext: str) -> str:
        return "{}"


class Store:
    async def record(self, *args: object) -> None:
        return None

    def __init__(self) -> None:
        self.encrypted: str | None = None

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator["Store"]:
        yield self

    async def create(self, source: DataSource, encrypted: str | None) -> DataSource:
        self.encrypted = encrypted
        return source


class SourceTests(unittest.IsolatedAsyncioTestCase):
    async def test_credentials_are_encrypted_and_config_is_allowlisted(self) -> None:
        store = Store()
        service = Sources(store.transaction, Access(), Registry(), Cipher())
        user, workspace = uuid4(), uuid4()
        source = await service.create(
            user, workspace, "Source", "test", {"path": "sample"}, {"password": "secret"}
        )
        self.assertEqual(source.config, {"path": "sample"})
        self.assertEqual(store.encrypted, "encrypted")
        with self.assertRaises(InvalidInput):
            await service.create(user, workspace, "Source", "test", {"password": "secret"}, {})
