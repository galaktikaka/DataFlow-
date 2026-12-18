"""Source readers for the e-commerce contract."""

import asyncio
import csv
import http.client
import ipaddress
import json
import re
import socket
import ssl
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from dataflow_etl.engine import Batch, Cursor, row_cursor

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def table_identifier(value: str) -> str:
    parts = value.split(".")
    if not 1 <= len(parts) <= 2 or not all(_IDENTIFIER.fullmatch(p) for p in parts):
        raise ValueError("Invalid table identifier")
    return ".".join(f'"{p}"' for p in parts)


def select_columns(columns: list[str] | None) -> str:
    if columns is None:
        return "*"
    if (
        not isinstance(columns, list)
        or not columns
        or not all(isinstance(column, str) and _IDENTIFIER.fullmatch(column) for column in columns)
        or not {"updated_at", "event_id"}.issubset(columns)
    ):
        raise ValueError("Selected columns must include event_id and updated_at")
    return ", ".join(f'"{column}"' for column in columns)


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
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Invalid REST URL") from exc
    if (
        parsed.scheme != "https"
        or host not in allowed_hosts
        or not host
        or port not in (None, 443)
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or any(c in url for c in "\r\n")
    ):
        raise ValueError("REST endpoint must be an allowlisted HTTPS URL")
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    ips = {entry[4][0] for entry in addresses}
    if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
        raise ValueError("REST endpoint must resolve to public addresses")
    if any(
        key.lower() not in {"authorization", "x-api-key"} or "\r" in value or "\n" in value
        for key, value in headers.items()
    ):
        raise ValueError("Invalid REST credentials")
    raw = socket.create_connection((sorted(ips)[0], 443), timeout=30)
    try:
        tls = ssl.create_default_context()
        tls.minimum_version = ssl.TLSVersion.TLSv1_2
        secured = tls.wrap_socket(raw, server_hostname=host)
    except BaseException:
        raw.close()
        raise
    connection = http.client.HTTPConnection(host, timeout=30)
    connection.sock = secured
    try:
        connection.request("GET", parsed.path or "/", headers={**headers, "Host": host})
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise ValueError("REST source returned an unsuccessful status")
        content = response.read(16 * 1024 * 1024 + 1)
        if len(content) > 16 * 1024 * 1024:
            raise ValueError("REST response exceeds 16 MiB")
    finally:
        connection.close()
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
    columns: list[str] | None = None,
) -> Iterator[Batch]:
    import asyncpg

    if not 1 <= size <= 100_000:
        raise ValueError("Invalid batch size")
    name = table_identifier(table)
    projection = select_columns(columns)

    async def page(cursor: Cursor | None) -> list[dict[str, object]]:
        connection = await asyncpg.connect(dsn, timeout=10, command_timeout=60)
        try:
            async with connection.transaction(readonly=True):
                records = await connection.fetch(
                    f"SELECT {projection} FROM {name} WHERE "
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
