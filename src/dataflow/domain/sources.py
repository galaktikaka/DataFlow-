"""Source definitions exposed without credential material."""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class DataSource:
    id: UUID
    workspace_id: UUID
    name: str
    kind: str
    config: dict[str, object]
    created_at: datetime


@dataclass(frozen=True, slots=True)
class StoredSource:
    source: DataSource
    encrypted_credentials: str | None = field(repr=False)
