"""At-least-once batch ingestion. Airflow owns scheduling and retries."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from dataflow_etl.contracts import ContractError, normalize, timestamp

Cursor = tuple[str, str]


@dataclass(frozen=True)
class Batch:
    rows: list[dict[str, object]]
    cursor: Cursor | None


class Bronze(Protocol):
    def write(self, workspace: str, pipeline: str, rows: list[dict[str, object]]) -> str: ...
    def dead_letter(
        self, workspace: str, pipeline: str, object_key: str, errors: list[dict[str, object]]
    ) -> None: ...


class Silver(Protocol):
    def write(self, workspace: str, pipeline: str, rows: list[dict[str, object]]) -> None: ...


class Checkpoints(Protocol):
    def load(self) -> Cursor | None: ...
    def save(self, cursor: Cursor) -> None: ...


class Lineage(Protocol):
    def record(self, key: str, accepted: int, rejected: int) -> None: ...


@dataclass
class Result:
    batches: int = 0
    accepted: int = 0
    rejected: int = 0


def row_cursor(row: dict[str, object]) -> Cursor:
    # Normalize timestamps so lexicographic ordering matches chronological ordering.
    from uuid import UUID

    try:
        event_id = str(UUID(str(row["event_id"])))
    except (KeyError, ValueError, TypeError) as exc:
        raise ContractError("Invalid cursor event_id") from exc
    return timestamp(row.get("updated_at")), event_id


def ingest(
    workspace: str,
    pipeline: str,
    batches: Iterable[Batch],
    bronze: Bronze,
    silver: Silver,
    checkpoints: Checkpoints | None,
    lineage: Lineage | None = None,
    defer_checkpoint: bool = False,
) -> Result:
    """Commit a cursor only after all durable writes succeed. Replays are expected."""
    result = Result()
    previous = checkpoints.load() if checkpoints else None
    initial = previous
    for batch in batches:
        if not batch.rows:
            continue
        if checkpoints and (batch.cursor is None or (previous and batch.cursor <= previous)):
            raise ValueError("Incremental batch cursor must advance")
        key = bronze.write(workspace, pipeline, batch.rows)
        valid: list[dict[str, object]] = []
        errors: list[dict[str, object]] = []
        for index, row in enumerate(batch.rows):
            try:
                valid.append(normalize(row).record())
            except ContractError as exc:
                errors.append({"row_index": index, "reason": str(exc), "record": row})
        if errors:
            bronze.dead_letter(workspace, pipeline, key, errors)
        if valid:
            silver.write(workspace, pipeline, valid)
        if lineage:
            lineage.record(key, len(valid), len(errors))
        if checkpoints and batch.cursor:
            if not defer_checkpoint:
                checkpoints.save(batch.cursor)
            previous = batch.cursor
        result.batches += 1
        result.accepted += len(valid)
        result.rejected += len(errors)
    if checkpoints and defer_checkpoint and previous is not None and previous != initial:
        checkpoints.save(previous)
    return result
