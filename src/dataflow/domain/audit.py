"""Public audit history entries."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class AuditEntry:
    id: UUID
    workspace_id: UUID
    actor_id: UUID | None
    action: str
    resource_id: UUID
    request_id: str | None
    created_at: datetime
