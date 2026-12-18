"""Load synthetic NDJSON into a local demo source. Never use against production."""

import argparse
import asyncio
import json
import os
from collections.abc import Iterator
from itertools import islice
from pathlib import Path
from uuid import UUID

from dataflow_etl.contracts import normalize
from dataflow_etl.sources import file_rows


def batches(path: Path, size: int = 1000) -> Iterator[list[dict[str, object]]]:
    rows = (normalize(row).record() for row in file_rows(path))
    while batch := list(islice(rows, size)):
        yield batch


async def seed_postgres(path: Path, dsn: str) -> int:
    from datetime import datetime

    import asyncpg

    conn = await asyncpg.connect(dsn)
    count = 0
    try:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS ecommerce_events (
                event_id uuid PRIMARY KEY, event_time timestamptz NOT NULL,
                updated_at timestamptz NOT NULL, source_version bigint NOT NULL,
                event_type text NOT NULL, user_id text NOT NULL, session_id text NOT NULL,
                product_id text NOT NULL, order_id text NOT NULL, quantity integer NOT NULL,
                amount_cents bigint NOT NULL, currency text NOT NULL,
                schema_version integer NOT NULL
            )
        """)
        await conn.execute(
            "CREATE INDEX IF NOT EXISTS ix_ecommerce_events_watermark "
            "ON ecommerce_events(updated_at,event_id)"
        )
        for batch in batches(path):
            values = [
                (
                    UUID(str(r["event_id"])),
                    datetime.fromisoformat(str(r["event_time"])),
                    datetime.fromisoformat(str(r["updated_at"])),
                    int(str(r["source_version"])),
                    r["event_type"],
                    r["user_id"],
                    r["session_id"],
                    r["product_id"],
                    r["order_id"],
                    r["quantity"],
                    r["amount_cents"],
                    r["currency"],
                    r["schema_version"],
                )
                for r in batch
            ]
            await conn.executemany(
                """
                INSERT INTO ecommerce_events
                (event_id,event_time,updated_at,source_version,event_type,user_id,session_id,
                 product_id,order_id,quantity,amount_cents,currency,schema_version)
                VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13)
                ON CONFLICT(event_id) DO UPDATE SET
                 event_time=EXCLUDED.event_time, updated_at=EXCLUDED.updated_at,
                 source_version=EXCLUDED.source_version, event_type=EXCLUDED.event_type,
                 user_id=EXCLUDED.user_id, session_id=EXCLUDED.session_id,
                 product_id=EXCLUDED.product_id, order_id=EXCLUDED.order_id,
                 quantity=EXCLUDED.quantity, amount_cents=EXCLUDED.amount_cents,
                 currency=EXCLUDED.currency, schema_version=EXCLUDED.schema_version
                WHERE EXCLUDED.source_version > ecommerce_events.source_version
            """,
                values,
            )
            count += len(batch)
    finally:
        await conn.close()
    return count


def seed_s3(path: Path, workspace: str, key: str) -> None:
    import boto3

    if not key or key.startswith("/") or ".." in key.split("/"):
        raise ValueError("Invalid relative key")
    client = boto3.client(
        "s3",
        endpoint_url=os.environ["DATAFLOW_S3_ENDPOINT"],
        aws_access_key_id=os.environ["DATAFLOW_S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["DATAFLOW_S3_SECRET_KEY"],
        region_name="us-east-1",
    )
    bucket = os.environ["DATAFLOW_INPUT_BUCKET"]
    # The operator creates the demo input bucket explicitly.
    client.upload_file(str(path), bucket, f"workspaces/{UUID(workspace)}/{key}")


def seed_kafka(path: Path, workspace: str, topic: str) -> int:
    import re

    from confluent_kafka import Producer
    from confluent_kafka.admin import AdminClient, NewTopic

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", topic):
        raise ValueError("Invalid logical topic")
    name = f"df.{UUID(workspace)}.{topic}"
    broker = os.environ["DATAFLOW_KAFKA_BOOTSTRAP"]
    admin = AdminClient({"bootstrap.servers": broker})
    from confluent_kafka import KafkaError, KafkaException

    try:
        admin.create_topics([NewTopic(name, num_partitions=1, replication_factor=1)])[name].result(
            30
        )
    except KafkaException as exc:
        if exc.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
            raise
    producer = Producer({"bootstrap.servers": broker})
    errors: list[str] = []

    def delivered(error, message):
        if error:
            errors.append(str(error))

    count = 0
    for batch in batches(path):
        for row in batch:
            producer.produce(
                name, key=str(row["event_id"]), value=json.dumps(row), on_delivery=delivered
            )
            producer.poll(0)
            count += 1
        if producer.flush(30) or errors:
            raise RuntimeError("Kafka delivery failed")
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", choices=("postgres", "s3", "kafka"))
    parser.add_argument("path", type=Path)
    parser.add_argument("--workspace")
    parser.add_argument("--key", default="demo.ndjson")
    parser.add_argument("--topic", default="ecommerce")
    args = parser.parse_args()
    if args.destination == "postgres":
        print(asyncio.run(seed_postgres(args.path, os.environ["DATAFLOW_DEMO_POSTGRES_DSN"])))
    else:
        if not args.workspace:
            parser.error("--workspace is required for S3 and Kafka")
        if args.destination == "s3":
            seed_s3(args.path, args.workspace, args.key)
        else:
            print(seed_kafka(args.path, args.workspace, args.topic))


if __name__ == "__main__":
    main()
