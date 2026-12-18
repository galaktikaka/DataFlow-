"""Durable MinIO, ClickHouse and PostgreSQL adapters."""

import asyncio
import hashlib
import json
from typing import Any
from uuid import UUID

import httpx

from dataflow_etl.engine import Cursor


def ndjson(rows: list[dict[str, object]]) -> bytes:
    return "".join(
        json.dumps(row, sort_keys=True, separators=(",", ":"), default=str) + "\n" for row in rows
    ).encode()


class ObjectStore:
    def __init__(self, client: Any, bucket: str) -> None:
        self.client = client
        self.bucket = bucket

    def write(self, workspace: str, pipeline: str, rows: list[dict[str, object]]) -> str:
        data = ndjson(rows)
        digest = hashlib.sha256(data).hexdigest()
        key = f"bronze/{workspace}/{pipeline}/{digest}.ndjson"
        self.client.put_object(
            Bucket=self.bucket, Key=key, Body=data, ContentType="application/x-ndjson"
        )
        return key

    def dead_letter(
        self, workspace: str, pipeline: str, object_key: str, errors: list[dict[str, object]]
    ) -> None:
        data = ndjson([{"bronze_key": object_key, "errors": errors}])
        digest = hashlib.sha256(data).hexdigest()
        key = f"dlq/{workspace}/{pipeline}/{digest}.ndjson"
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType="application/x-ndjson",
        )


class ClickHouseSilver:
    def __init__(self, url: str, user: str, password: str) -> None:
        self.url = url
        self.auth = (user, password)

    def write(self, workspace: str, pipeline: str, rows: list[dict[str, object]]) -> None:
        data = ndjson([{"workspace_id": workspace, "pipeline_id": pipeline, **row} for row in rows])
        response = httpx.post(
            self.url,
            params={
                "query": "INSERT INTO dataflow.silver_events FORMAT JSONEachRow",
                "date_time_input_format": "best_effort",
            },
            content=data,
            auth=self.auth,
            timeout=60,
        )
        response.raise_for_status()


class PostgresCheckpoints:
    """Compare-and-swap prevents concurrent runs from overwriting a newer cursor."""

    def __init__(self, dsn: str, workspace: str, pipeline: str) -> None:
        self.dsn = dsn
        self.workspace = UUID(workspace)
        self.pipeline = UUID(pipeline)
        self.previous: Cursor | None = None

    def load(self) -> Cursor | None:
        import asyncpg

        async def read() -> Cursor | None:
            conn = await asyncpg.connect(self.dsn, timeout=10)
            try:
                value = await conn.fetchval(
                    "SELECT cursor FROM etl_checkpoints WHERE workspace_id=$1 AND pipeline_id=$2",
                    self.workspace,
                    self.pipeline,
                )
                return tuple(json.loads(value)) if value else None
            finally:
                await conn.close()

        self.previous = asyncio.run(read())
        return self.previous

    def save(self, cursor: Cursor) -> None:
        import asyncpg

        async def write() -> None:
            conn = await asyncpg.connect(self.dsn, timeout=10)
            try:
                if self.previous is None:
                    result = await conn.execute(
                        "INSERT INTO etl_checkpoints(workspace_id,pipeline_id,cursor) "
                        "VALUES($1,$2,$3::jsonb) ON CONFLICT DO NOTHING",
                        self.workspace,
                        self.pipeline,
                        json.dumps(cursor),
                    )
                else:
                    result = await conn.execute(
                        "UPDATE etl_checkpoints SET cursor=$3::jsonb, updated_at=now() "
                        "WHERE workspace_id=$1 AND pipeline_id=$2 AND cursor=$4::jsonb",
                        self.workspace,
                        self.pipeline,
                        json.dumps(cursor),
                        json.dumps(self.previous),
                    )
                if result.endswith(" 0"):
                    raise RuntimeError("Checkpoint changed concurrently; retry the run")
            finally:
                await conn.close()

        asyncio.run(write())
        self.previous = cursor


class PostgresLineage:
    def __init__(self, dsn: str, run: str) -> None:
        self.dsn = dsn
        self.run = UUID(run)

    def record(self, key: str, accepted: int, rejected: int) -> None:
        import asyncpg

        async def write() -> None:
            conn = await asyncpg.connect(self.dsn, timeout=10)
            try:
                await conn.execute(
                    "INSERT INTO etl_batches(run_id,bronze_key,accepted,rejected) "
                    "VALUES($1,$2,$3,$4) ON CONFLICT DO NOTHING",
                    self.run,
                    key,
                    accepted,
                    rejected,
                )
            finally:
                await conn.close()

        asyncio.run(write())
