"""Pipeline definitions and run states."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Pipeline:
    id: UUID
    workspace_id: UUID
    name: str
    source_id: UUID
    version: int
    created_at: datetime


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


def cancel_status(status: RunStatus) -> RunStatus:
    from dataflow.domain.errors import Conflict

    if status is RunStatus.CANCELLED:
        return status
    if status is not RunStatus.QUEUED:
        raise Conflict("Only queued runs can be cancelled in this phase")
    return RunStatus.CANCELLED


@dataclass(frozen=True, slots=True)
class PipelineRun:
    id: UUID
    workspace_id: UUID
    pipeline_id: UUID
    created_by: UUID
    idempotency_key: str
    status: RunStatus
    created_at: datetime
    finished_at: datetime | None
