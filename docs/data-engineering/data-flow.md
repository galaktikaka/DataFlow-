# Data Flow and consistency

## Responsibilities

Airflow schedules and retries the ingestion, dbt build and completion tasks. The API persists an immutable execution request and triggers the DAG using a deterministic run ID. The worker reads source data, writes raw objects to MinIO, validates and writes Silver to ClickHouse, and records batch lineage in PostgreSQL. dbt rebuilds Gold tables from Silver. The API reads Gold with workspace and pipeline filters.

~~~mermaid
flowchart TD
    API["Backend API"] --> AF["Airflow DAG"]
    AF --> SRC["Source readers"]
    SRC --> BR["MinIO Bronze"]
    BR --> VA["Validation and DLQ"]
    VA --> SI["ClickHouse Silver"]
    SI --> DBT["dbt Gold models"]
    DBT --> API
    VA --> META["PostgreSQL checkpoints and lineage"]
~~~

Sources are PostgreSQL, HTTPS JSON, CSV/JSON/NDJSON, workspace-prefixed S3 objects and workspace-prefixed Kafka topics. The REST reader accepts one JSON array or an `items` array up to 16 MiB. It does not implement remote pagination. JSON arrays have a 16 MiB limit. Prefer NDJSON for larger files.

## Modes

| Mode | Behavior |
| --- | --- |
| Full | Reads the complete source and does not change the incremental checkpoint. |
| Incremental | Uses the persisted `(updated_at, event_id)` watermark. PostgreSQL uses keyset pagination. File, S3 and REST inputs must be strictly ordered by that key. |
| Backfill | Reads a half-open `[start, end)` event-time range without modifying the incremental checkpoint. Both bounds require time zones. |
| Stream | Consumes Kafka microbatches for a bounded duration. Repeated runs reuse the pipeline consumer group. This is not a permanently running streaming service. |

PostgreSQL source tables require all event contract columns and a stable unique event ID. An optional column projection must include event_id and updated_at and should include the remaining contract fields. Index (updated_at, event_id) for keyset reads. The source must maintain a strictly advancing update watermark when a row changes. Late records behind the saved watermark can be missed. Use a backfill or a CDC source with a suitable ordering guarantee when this is possible.

## Consistency and recovery

Delivery is at least once. There is no distributed transaction across MinIO, ClickHouse, PostgreSQL and Kafka. Bronze objects use content hashes. Silver uses `ReplacingMergeTree(source_version)` keyed by workspace, pipeline and event ID. Queries used by dbt apply `FINAL` to resolve versions before aggregation. A repeated key and version must have identical contents. Conflicting equal versions have no deterministic winner.

A checkpoint advances after Bronze, Silver, DLQ and lineage writes succeed. PostgreSQL checkpoints use compare-and-swap to reject concurrent advances. For file, S3 and REST inputs the checkpoint is deferred until the entire ordered input has been checked. PostgreSQL advances per batch. Kafka offsets are committed after durable writes and lineage. A crash before acknowledgement can replay data. Invalid rows are stored in the Bronze bucket under `dlq/`; invalid cursor fields stop incremental processing because a safe watermark cannot be established.

Airflow limits the DAG to one active run. Direct concurrent writers are still possible and can cause duplicate physical rows. The dbt build replaces global Gold tables after ingestion, so readers can observe old Gold until the build completes. A failed build can leave different marts at different refresh points. Rerun the same request to retry a failed Airflow task, or create a new run for a failed terminal DAG.

## Physical layout

| Store | Structure |
| --- | --- |
| MinIO | `dataflow-bronze/bronze/{workspace}/{pipeline}/{sha256}.ndjson` and `dlq/{workspace}/{pipeline}/{sha256}.ndjson` |
| ClickHouse | `dataflow.silver_events`, seven `gold_*` tables and `stg_events` view |
| PostgreSQL | `etl_requests` per run, `etl_batches` per run and raw object, `etl_checkpoints` per workspace and pipeline |
| Kafka | `df.{workspace}.{topic}` and group `df-{workspace}-{pipeline}` |

Silver columns and types are defined in [the ClickHouse DDL](../../engineering/clickhouse/001-silver.sql). Its partition key is a stable hash of workspace, pipeline and event ID modulo 16. The same key always lands in the same partition. The sorting key is the same identity tuple. Gold groups by workspace, pipeline and UTC event day, plus product for popularity. Gold is currently unpartitioned. PostgreSQL metadata migrations are in `alembic/versions`.

## Quality and evolution

The [v1 contract](../../engineering/dataflow_etl/contracts.py) requires a UUID event ID, timezone-aware event and update timestamps, a positive source version, user/session/product IDs, USD currency and nonnegative integer quantities and cents. Sales and returns require an order ID. Supported event types are view, sale and return. Unknown additive fields are retained in Bronze and ignored in Silver. Unsupported versions and invalid fields go to DLQ. Breaking changes require a new normalizer, migration and compatibility tests before enabling the version.

dbt tests check event key uniqueness and allowed event types. Metrics are defined in [the mart SQL](../../engineering/dbt/models/marts).

| Mart | Definition |
| --- | --- |
| Sales | Sale event count and units sold |
| Revenue | Gross sale cents minus returned cents |
| Average order | Gross sale cents divided by distinct sale orders |
| Conversion | Distinct sessions with a sale divided by all sessions |
| Returns | Return event count and returned cents |
| Activity | Distinct users, sessions and total events |
| Popularity | Views and units sold per product |

Metrics are event-day metrics, so a return can affect a different day from its sale. The synthetic dataset is illustrative and does not enforce accounting reconciliation across days.

## Scaling and security limits

The Compose stack is a local, single-node development deployment. Kafka uses plaintext and one replica. MinIO and ClickHouse use local development credentials. Do not expose it to untrusted networks. Source credentials are encrypted by the backend and decrypted in the worker. Use distinct read-only PostgreSQL accounts and operator-controlled host allowlists. REST connections pin checked public IP addresses and verify TLS. S3 keys and Kafka topic names are workspace-prefixed.

Local file sources share the configured root and are intended for trusted local operators. A shared root does not provide tenant-level file authorization. Production deployment needs per-tenant storage ACLs, network policies, authenticated TLS brokers, secret management, resource quotas and retention controls. Large global dbt rebuilds and `FINAL` queries limit throughput. The million-row generator streams records, but end-to-end capacity has not been benchmarked.
