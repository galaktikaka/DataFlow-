from collections.abc import Iterator

import pytest
from dataflow_etl.engine import Batch, Cursor, ingest, row_cursor
from dataflow_etl.generator import events
from dataflow_etl.sources import ordered_batches


class Store:
    def __init__(self) -> None:
        self.objects: dict[str, list[dict[str, object]]] = {}
        self.errors: list[dict[str, object]] = []
        self.rows: dict[str, dict[str, object]] = {}
        self.cursor: Cursor | None = None
        self.fail_checkpoint = False

    def write(self, workspace: str, pipeline: str, rows: list[dict]) -> None:
        for row in rows:
            self.rows[str(row["event_id"])] = row

    def load(self) -> Cursor | None:
        return self.cursor

    def save(self, cursor: Cursor) -> None:
        if self.fail_checkpoint:
            raise RuntimeError("simulated failure")
        self.cursor = cursor


class Bronze:
    def __init__(self) -> None:
        self.writes = 0
        self.errors: list[dict] = []

    def write(self, workspace: str, pipeline: str, rows: list[dict]) -> str:
        self.writes += 1
        return "bronze-key"

    def dead_letter(self, workspace: str, pipeline: str, key: str, errors: list[dict]) -> None:
        self.errors.extend(errors)


def test_checkpoint_failure_replays_without_duplicate_silver_rows() -> None:
    rows = list(events(5))
    bronze = Bronze()
    store = Store()
    store.fail_checkpoint = True

    def batches() -> Iterator[Batch]:
        yield Batch(rows, row_cursor(rows[-1]))

    with pytest.raises(RuntimeError):
        ingest("workspace", "pipeline", batches(), bronze, store, store)
    assert store.cursor is None
    store.fail_checkpoint = False
    result = ingest("workspace", "pipeline", batches(), bronze, store, store)
    assert result.accepted == 5
    assert len(store.rows) == 5
    assert bronze.writes == 2
    assert store.cursor == row_cursor(rows[-1])


def test_invalid_records_are_dead_lettered_before_checkpoint() -> None:
    row = next(events(1))
    invalid = {**row, "event_type": "unknown"}
    bronze = Bronze()
    store = Store()
    result = ingest("w", "p", [Batch([invalid], row_cursor(row))], bronze, store, store)
    assert result.rejected == 1
    assert len(bronze.errors) == 1
    assert store.cursor == row_cursor(row)


def test_incremental_file_resume_and_ordering() -> None:
    rows = list(events(8))
    cursor = row_cursor(rows[3])
    pages = list(ordered_batches(iter(rows), 2, after=cursor, incremental=True))
    assert [row for page in pages for row in page.rows] == rows[4:]
    assert pages[-1].cursor == row_cursor(rows[-1])
    with pytest.raises(ValueError):
        list(ordered_batches(iter(reversed(rows)), 2, incremental=True))


def test_lineage_failure_prevents_checkpoint_advance() -> None:
    row = next(events(1))
    store = Store()

    class FailedLineage:
        def record(self, key: str, accepted: int, rejected: int) -> None:
            raise RuntimeError("Simulated lineage failure")

    with pytest.raises(RuntimeError):
        ingest("w", "p", [Batch([row], row_cursor(row))], Bronze(), store, store, FailedLineage())
    assert store.cursor is None


def test_file_failure_does_not_advance_deferred_checkpoint() -> None:
    rows = list(events(4))
    store = Store()

    def invalid_order():
        yield Batch(rows[:2], row_cursor(rows[1]))
        raise ValueError("Unsorted input")

    with pytest.raises(ValueError):
        ingest("w", "p", invalid_order(), Bronze(), store, store, defer_checkpoint=True)
    assert store.cursor is None
