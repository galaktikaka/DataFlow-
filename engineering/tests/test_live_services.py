"""Opt-in tests against disposable PostgreSQL, MinIO, ClickHouse and Kafka."""

import asyncio
import os
import time
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import pytest
from dataflow_etl.engine import ingest, row_cursor
from dataflow_etl.generator import events
from dataflow_etl.kafka import consume_batch
from dataflow_etl.sources import ordered_batches
from dataflow_etl.storage import (
    ClickHouseSilver,
    ObjectStore,
    PostgresCheckpoints,
    PostgresLineage,
    ndjson,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("DATAFLOW_ENGINEERING_TESTS") != "1",
    reason="Disposable engineering services are required",
)


def test_live_replay_checkpoint_and_kafka() -> None:
    import asyncpg
    import boto3
    from confluent_kafka import Consumer, Producer
    from confluent_kafka.admin import AdminClient, NewTopic

    dsn = os.environ["DATAFLOW_TEST_METADATA_DSN"]
    if not urlsplit(dsn).path.endswith("_test"):
        pytest.fail("Use a disposable metadata database ending in _test")
    workspace, pipeline, run, source, user = (uuid4() for _ in range(5))
    rows = list(events(5, seed=123))
    endpoint = os.environ["DATAFLOW_TEST_CLICKHOUSE_URL"]
    ch_user = os.environ["DATAFLOW_TEST_CLICKHOUSE_USER"]
    ch_password = os.environ["DATAFLOW_TEST_CLICKHOUSE_PASSWORD"]
    s3 = boto3.client(
        "s3",
        endpoint_url=os.environ["DATAFLOW_TEST_S3_ENDPOINT"],
        aws_access_key_id=os.environ["DATAFLOW_TEST_S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["DATAFLOW_TEST_S3_SECRET_KEY"],
        region_name="us-east-1",
    )
    bucket = os.environ["DATAFLOW_TEST_S3_BUCKET"]

    async def seed() -> None:
        conn = await asyncpg.connect(dsn)
        try:
            async with conn.transaction():
                await conn.execute(
                    "INSERT INTO users(id,email,display_name,password_hash) "
                    "VALUES($1,$2,'test','test')",
                    user,
                    f"test-{user}@example.invalid",
                )
                await conn.execute("INSERT INTO workspaces(id,name) VALUES($1,'test')", workspace)
                await conn.execute(
                    "INSERT INTO data_sources(id,workspace_id,name,kind,config) "
                    "VALUES($1,$2,'test','csv','{}')",
                    source,
                    workspace,
                )
                await conn.execute(
                    "INSERT INTO pipelines(id,workspace_id,name,config,source_id) "
                    "VALUES($1,$2,'test','{}',$3)",
                    pipeline,
                    workspace,
                    source,
                )
                await conn.execute(
                    "INSERT INTO pipeline_runs "
                    "(id,workspace_id,pipeline_id,created_by,idempotency_key) "
                    "VALUES($1,$2,$3,$4,'test')",
                    run,
                    workspace,
                    pipeline,
                    user,
                )
        finally:
            await conn.close()

    asyncio.run(seed())
    bronze = ObjectStore(s3, bucket)
    silver = ClickHouseSilver(endpoint, ch_user, ch_password)
    checkpoint = PostgresCheckpoints(dsn, str(workspace), str(pipeline))
    lineage = PostgresLineage(dsn, str(run))

    class FailingCheckpoint:
        def load(self):
            return checkpoint.load()

        def save(self, cursor):
            raise RuntimeError("Simulated interruption after durable writes")

    def batches():
        return ordered_batches(iter(rows), 5, incremental=True)

    with pytest.raises(RuntimeError):
        ingest(
            str(workspace), str(pipeline), batches(), bronze, silver, FailingCheckpoint(), lineage
        )
    assert checkpoint.load() is None
    ingest(str(workspace), str(pipeline), batches(), bronze, silver, checkpoint, lineage)
    assert checkpoint.load() == row_cursor(rows[-1])
    response = httpx.post(
        endpoint,
        auth=(ch_user, ch_password),
        content=(
            f"SELECT count() FROM dataflow.silver_events FINAL "
            f"WHERE workspace_id=toUUID('{workspace}')"
        ),
        timeout=30,
    )
    response.raise_for_status()
    assert int(response.text.strip()) == len(rows)

    broker = os.environ["DATAFLOW_TEST_KAFKA_BOOTSTRAP"]
    topic = f"dataflow-test-{uuid4().hex}"
    admin = AdminClient({"bootstrap.servers": broker})
    admin.create_topics([NewTopic(topic, num_partitions=1, replication_factor=1)])[topic].result(30)
    producer = Producer({"bootstrap.servers": broker})
    producer.produce(topic, value=ndjson([rows[0]]).strip())
    assert producer.flush(20) == 0
    consumer = Consumer(
        {
            "bootstrap.servers": broker,
            "group.id": f"test-{uuid4()}",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
            "enable.auto.offset.store": False,
        }
    )
    consumer.subscribe([topic])
    try:
        deadline = time.monotonic() + 40
        result = None
        while time.monotonic() < deadline:
            result = ingest(
                str(workspace),
                str(pipeline),
                consume_batch(consumer, 10, 1),
                bronze,
                silver,
                None,
                lineage,
            )
            if result.batches:
                break
        assert result and result.accepted == 1
    finally:
        consumer.close()
