"""Airflow task entry points. Run configuration comes from the metadata database."""

import asyncio
import json
import os
import time
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import quote
from uuid import UUID, uuid4

from dataflow_etl.engine import Batch, Result, ingest
from dataflow_etl.kafka import consume_batch
from dataflow_etl.sources import file_rows, ordered_batches, postgres_batches, rest_rows, s3_rows
from dataflow_etl.storage import (
    ClickHouseSilver,
    ObjectStore,
    PostgresCheckpoints,
    PostgresLineage,
)


def required(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing environment variable {name}")
    return value


async def claim(workspace: str, run: str) -> dict:
    import asyncpg

    conn = await asyncpg.connect(required("DATAFLOW_METADATA_DSN"), timeout=10)
    try:
        async with conn.transaction():
            row = await conn.fetchrow(
                """SELECT r.status, r.pipeline_id, q.mode, q.options, s.kind, s.config,
                          s.encrypted_credentials
                   FROM pipeline_runs r
                   JOIN etl_requests q ON q.run_id=r.id
                   JOIN pipelines p ON p.id=r.pipeline_id AND p.workspace_id=r.workspace_id
                   JOIN data_sources s ON s.id=p.source_id AND s.workspace_id=p.workspace_id
                   WHERE r.workspace_id=$1 AND r.id=$2 FOR UPDATE OF r""",
                UUID(workspace),
                UUID(run),
            )
            if row is None or row["status"] not in ("queued", "running"):
                raise RuntimeError("Run is missing or cannot be executed")
            if row["status"] == "queued":
                await conn.execute(
                    "UPDATE pipeline_runs SET status='running' WHERE id=$1", UUID(run)
                )
                await conn.execute(
                    "INSERT INTO audit_logs(id,workspace_id,actor_id,action,resource_id) "
                    "SELECT $1,workspace_id,created_by,'run.started',id "
                    "FROM pipeline_runs WHERE id=$2",
                    uuid4(),
                    UUID(run),
                )
            return dict(row)
    finally:
        await conn.close()


async def finish(workspace: str, run: str, status: str) -> None:
    import asyncpg

    if status not in ("succeeded", "failed"):
        raise ValueError("Invalid terminal status")
    conn = await asyncpg.connect(required("DATAFLOW_METADATA_DSN"), timeout=10)
    try:
        async with conn.transaction():
            row = await conn.fetchrow(
                "UPDATE pipeline_runs SET status=$3, finished_at=now() "
                "WHERE workspace_id=$1 AND id=$2 AND "
                "(status='running' OR ($3='failed' AND status='queued')) RETURNING created_by",
                UUID(workspace),
                UUID(run),
                status,
            )
            if row:
                await conn.execute(
                    "INSERT INTO audit_logs(id,workspace_id,actor_id,action,resource_id) "
                    "VALUES($1,$2,$3,$4,$5)",
                    uuid4(),
                    UUID(workspace),
                    row["created_by"],
                    "run." + status,
                    UUID(run),
                )
    finally:
        await conn.close()


def safe_path(root: str, value: str) -> Path:
    base = Path(root).resolve()
    path = (base / value).resolve(strict=True)
    if not path.is_relative_to(base) or not path.is_file():
        raise ValueError("Source path escapes the configured root")
    return path


def source_batches(
    kind: str,
    config: dict,
    credentials: dict,
    options: dict,
    workspace: str,
    s3: object,
    after: tuple[str, str] | None,
) -> Iterator[Batch]:
    size = int(options.get("batch_size", 1000))
    incremental = options["mode"] == "incremental"
    start, end = options.get("start"), options.get("end")
    if kind == "postgres":
        host = config["host"]
        allowed = set(required("DATAFLOW_POSTGRES_HOSTS").split(","))
        if host not in allowed:
            raise ValueError("PostgreSQL host is not allowed")
        dsn = (
            f"postgresql://{quote(credentials['user'], safe='')}:"
            f"{quote(credentials['password'], safe='')}@{host}:{int(config.get('port', 5432))}/"
            f"{quote(config['database'], safe='')}?sslmode="
            + ("require" if config.get("tls", True) else "disable")
        )
        yield from postgres_batches(
            dsn, config["table"], size, after, start, end, config.get("columns")
        )
        return
    if kind in ("csv", "json"):
        rows = file_rows(safe_path(required("DATAFLOW_CSV_ROOT"), config["path"]))
    elif kind == "rest":
        headers = {str(k): str(v) for k, v in credentials.items()}
        rows = rest_rows(config["url"], set(required("DATAFLOW_REST_HOSTS").split(",")), headers)
    elif kind == "s3":
        key = config["key"]
        if not isinstance(key, str) or not key or key.startswith("/") or ".." in key.split("/"):
            raise ValueError("Invalid S3 key")
        rows = s3_rows(s3, required("DATAFLOW_INPUT_BUCKET"), f"workspaces/{workspace}/{key}")
    else:
        raise ValueError("Unsupported source kind")
    if start or end:
        from dataflow_etl.contracts import timestamp

        rows = (
            row
            for row in rows
            if (not start or timestamp(row.get("event_time")) >= timestamp(start))
            and (not end or timestamp(row.get("event_time")) < timestamp(end))
        )
    yield from ordered_batches(rows, size, after, incremental)


def run(workspace: str, run_id: str) -> dict[str, int]:
    import boto3
    from cryptography.fernet import Fernet

    workspace, run_id = str(UUID(workspace)), str(UUID(run_id))
    metadata = asyncio.run(claim(workspace, run_id))
    pipeline = str(metadata["pipeline_id"])
    config = json.loads(metadata["config"])
    options = json.loads(metadata["options"])
    encrypted = metadata["encrypted_credentials"]
    credentials = (
        json.loads(
            Fernet(required("DATAFLOW_CREDENTIAL_ENCRYPTION_KEY").encode()).decrypt(
                encrypted.encode()
            )
        )
        if encrypted
        else {}
    )
    s3 = boto3.client(
        "s3",
        endpoint_url=required("DATAFLOW_S3_ENDPOINT"),
        aws_access_key_id=required("DATAFLOW_S3_ACCESS_KEY"),
        aws_secret_access_key=required("DATAFLOW_S3_SECRET_KEY"),
        region_name="us-east-1",
    )
    bucket = required("DATAFLOW_BRONZE_BUCKET")
    try:
        s3.head_bucket(Bucket=bucket)
    except Exception:
        # Bucket creation errors propagate. The local service account owns this bucket.
        s3.create_bucket(Bucket=bucket)
    bronze = ObjectStore(s3, bucket)
    silver = ClickHouseSilver(
        required("DATAFLOW_CLICKHOUSE_URL"),
        required("DATAFLOW_CLICKHOUSE_USER"),
        required("DATAFLOW_CLICKHOUSE_PASSWORD"),
    )
    total = Result()
    lineage = PostgresLineage(required("DATAFLOW_METADATA_DSN"), run_id)
    if options["mode"] == "stream":
        from confluent_kafka import Consumer

        if metadata["kind"] != "kafka":
            raise ValueError("Stream mode requires a Kafka source")
        topic = config["topic"]
        if not isinstance(topic, str) or not topic.replace("-", "").replace("_", "").isalnum():
            raise ValueError("Invalid logical topic")
        consumer = Consumer(
            {
                "bootstrap.servers": required("DATAFLOW_KAFKA_BOOTSTRAP"),
                "group.id": f"df-{workspace}-{pipeline}",
                "enable.auto.commit": False,
                "enable.auto.offset.store": False,
                "auto.offset.reset": "earliest",
            }
        )
        consumer.subscribe([f"df.{workspace}.{topic}"])
        try:
            deadline = time.monotonic() + int(options.get("max_seconds", 30))
            while time.monotonic() < deadline:
                result = ingest(
                    workspace,
                    pipeline,
                    consume_batch(consumer, int(options.get("batch_size", 1000)), 1),
                    bronze,
                    silver,
                    None,
                    lineage,
                )
                total.batches += result.batches
                total.accepted += result.accepted
                total.rejected += result.rejected
        finally:
            consumer.close()
    else:
        checkpoints = (
            PostgresCheckpoints(required("DATAFLOW_METADATA_DSN"), workspace, pipeline)
            if options["mode"] == "incremental"
            else None
        )
        after = checkpoints.load() if checkpoints else None
        batches = source_batches(
            metadata["kind"], config, credentials, options, workspace, s3, after
        )
        total = ingest(
            workspace,
            pipeline,
            batches,
            bronze,
            silver,
            checkpoints,
            lineage,
            defer_checkpoint=metadata["kind"] != "postgres",
        )
    return {"batches": total.batches, "accepted": total.accepted, "rejected": total.rejected}
