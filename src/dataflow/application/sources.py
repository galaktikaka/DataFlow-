"""Workspace-scoped source management and preview."""

from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID, uuid4

from dataflow.application.audit import AuditWriter
from dataflow.application.authorization import Authorization
from dataflow.application.connector_registry import ConnectorRegistry
from dataflow.domain.access import Permission
from dataflow.domain.connectors import preview_limit
from dataflow.domain.errors import InvalidInput, NotFound
from dataflow.domain.sources import DataSource, StoredSource
from dataflow.domain.workspace import Page


class CredentialCipher(Protocol):
    def encrypt(self, plaintext: str) -> str: ...
    def decrypt(self, ciphertext: str) -> str: ...


class SourceRepository(AuditWriter, Protocol):
    async def create(self, source: DataSource, encrypted: str | None) -> DataSource: ...
    async def get(self, workspace_id: UUID, source_id: UUID) -> StoredSource | None: ...
    async def list(
        self, workspace_id: UUID, limit: int, offset: int, kind: str | None
    ) -> Page[DataSource]: ...


SourceTransaction = Callable[[], AbstractAsyncContextManager[SourceRepository]]


class Sources:
    def __init__(
        self,
        transaction: SourceTransaction,
        access: Authorization,
        registry: ConnectorRegistry,
        cipher: CredentialCipher,
    ) -> None:
        self.transaction = transaction
        self.access = access
        self.registry = registry
        self.cipher = cipher

    async def create(
        self,
        user_id: UUID,
        workspace_id: UUID,
        name: str,
        kind: str,
        config: dict[str, object],
        credentials: dict[str, object],
    ) -> DataSource:
        await self.access.require(user_id, workspace_id, Permission.WRITE)
        name = name.strip()
        if not 1 <= len(name) <= 120:
            raise InvalidInput("Source name must contain 1 to 120 characters")
        connector = self.registry.get(kind)
        if not set(config).issubset(connector.config_fields):
            raise InvalidInput("Unsupported source configuration fields")
        if not {key.lower() for key in credentials}.issubset(connector.credential_fields):
            raise InvalidInput("Unsupported credential fields")
        encrypted = self.cipher.encrypt(json.dumps(credentials)) if credentials else None
        await connector.validate(config, credentials)
        # created_at is assigned by the database.
        from datetime import UTC, datetime

        source = DataSource(uuid4(), workspace_id, name, kind, config, datetime.now(UTC))
        async with self.transaction() as repo:
            saved = await repo.create(source, encrypted)
            await repo.record(workspace_id, user_id, "source.created", saved.id)
            return saved

    async def list_for_workspace(
        self, user_id: UUID, workspace_id: UUID, limit: int, offset: int, kind: str | None
    ) -> Page[DataSource]:
        await self.access.require(user_id, workspace_id, Permission.READ)
        async with self.transaction() as repo:
            return await repo.list(workspace_id, limit, offset, kind)

    async def preview(
        self, user_id: UUID, workspace_id: UUID, source_id: UUID, limit: int
    ) -> list[dict[str, object]]:
        await self.access.require(user_id, workspace_id, Permission.READ)
        preview_limit(limit)
        async with self.transaction() as repo:
            stored = await repo.get(workspace_id, source_id)
        if stored is None:
            raise NotFound("Data source not found")
        credentials = (
            json.loads(self.cipher.decrypt(stored.encrypted_credentials))
            if (stored.encrypted_credentials)
            else {}
        )
        connector = self.registry.get(stored.source.kind)
        return await connector.preview(stored.source.config, credentials, limit)
