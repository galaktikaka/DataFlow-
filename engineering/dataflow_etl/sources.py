"""Source readers for the e-commerce contract."""

import asyncio
import csv
import json
import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

import httpx

from dataflow_etl.engine import Batch, Cursor, row_cursor

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def table_identifier(value: str) -> str:
    parts = value.split(".")
    if not 1 <= len(parts) <= 2 or not all(_IDENTIFIER.fullmatch(p) for p in parts):
        raise ValueError("Invalid table identifier")
    return ".".join(f'"{p}"' for p in parts)


def file_rows(path: Path) -> Iterator[dict[str, object]]:
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as handle:
            yield from csv.DictReader(handle)
    elif path.suffix.lower() in {".ndjson", ".jsonl"}:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError("Expected JSON object")
                    yield row
    elif path.suffix.lower() == ".json":
        if path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("JSON array exceeds 16 MiB; use NDJSON for larger files")
        with path.open(encoding="utf-8") as handle:
            rows = json.load(handle)
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise ValueError("Expected JSON array of objects")
        yield from rows
    else:
        raise ValueError("Unsupported file format")


def ordered_batches(
    rows: Iterator[dict[str, object]],
    size: int,
    after: Cursor | None = None,
    incremental: bool = False,
) -> Iterator[Batch]:
    if not 1 <= size <= 100_000:
        raise ValueError("Invalid batch size")
    buffer: list[dict[str, object]] = []
    previous: Cursor | None = None
    for row in rows:
        cursor = row_cursor(row) if incremental else None
        if cursor is not None:
            if previous is not None and cursor <= previous:
                raise ValueError("Incremental file must be strictly ordered by updated_at,event_id")
            previous = cursor
            if after is not None and cursor <= after:
                continue
        buffer.append(row)
        if len(buffer) == size:
            yield Batch(buffer, cursor)
            buffer = []
    if buffer:
        yield Batch(buffer, previous)


def rest_rows(
    url: str, allowed_hosts: set[str], headers: dict[str, str]
) -> Iterator[dict[str, object]]:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in allowed_hosts or parsed.username:
        raise ValueError("REST endpoint must be HTTPS and explicitly allowlisted")
    with httpx.stream("GET", url, headers=headers, timeout=30, follow_redirects=False) as response:
        response.raise_for_status()
        content = bytearray()
        for chunk in response.iter_bytes():
            content.extend(chunk)
            if len(content) > 16 * 1024 * 1024:
                raise ValueError("REST response exceeds 16 MiB")
    rows = json.loads(content)
    if isinstance(rows, dict):
        rows = rows.get("items")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("Expected JSON array or items")
    yield from rows


def postgres_batches(
    dsn: str,
    table: str,
    size: int,
    after: Cursor | None = None,
    start: str | None = None,
    end: str | None = None,
) -> Iterator[Batch]:
    import asyncpg

    if not 1 <= size <= 100_000:
        raise ValueError("Invalid batch size")
    name = table_identifier(table)

    async def page(cursor: Cursor | None) -> list[dict[str, object]]:
        connection = await asyncpg.connect(dsn, timeout=10, command_timeout=60)
        try:
            async with connection.transaction(readonly=True):
                records = await connection.fetch(
                    f"SELECT * FROM {name} WHERE "
                    "($1::timestamptz IS NULL OR (updated_at,event_id) > ($1,$2::uuid)) "
                    "AND ($3::timestamptz IS NULL OR event_time >= $3) "
                    "AND ($4::timestamptz IS NULL OR event_time < $4) "
                    "ORDER BY updated_at,event_id LIMIT $5",
                    datetime.fromisoformat(cursor[0]) if cursor else None,
                    UUID(cursor[1]) if cursor else None,
                    datetime.fromisoformat(start) if start else None,
                    datetime.fromisoformat(end) if end else None,
                    size,
                )
                return [
                    {
                        key: value.isoformat()
                        if hasattr(value, "isoformat")
                        else str(value)
                        if key == "event_id"
                        else value
                        for key, value in record.items()
                    }
                    for record in records
                ]
        finally:
            await connection.close()

    cursor = after
    while rows := asyncio.run(page(cursor)):
        cursor = row_cursor(rows[-1])
        yield Batch(rows, cursor)


def s3_rows(client: object, bucket: str, key: str) -> Iterator[dict[str, object]]:
    """Read NDJSON from an operator-approved, workspace-prefixed object."""
    from typing import Any, cast

    s3 = cast(Any, client)
    body = s3.get_object(Bucket=bucket, Key=key)["Body"]
    try:
        for line in body.iter_lines():
            if line.strip():
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError("Expected JSON object in S3")
                yield row
    finally:
        body.close()
