# Data Engineer interview preparation

## Architecture

**Why use Bronze, Silver and Gold?** Bronze preserves the input for investigation and replay. Silver enforces a consistent event contract and resolves versions. Gold exposes business aggregates. In DataFlow the layers are MinIO, ClickHouse Silver and dbt models in ClickHouse respectively.

**Why Airflow?** It provides scheduling, task dependencies, retries and execution history. DataFlow triggers a DAG through the Airflow API. The ingestion code moves data and maintains checkpoints. It does not implement its own scheduler.

**Why ClickHouse?** Columnar storage and aggregation suit analytical queries. PostgreSQL remains the transactional metadata store. The Silver table uses ReplacingMergeTree and the dbt staging view uses FINAL to resolve versions at query time.

## Reliability

**What happens if the worker crashes after writing Silver?** The checkpoint or Kafka offset may not have advanced. The next attempt replays records. Silver resolves identical keys and versions logically. Physical duplicates can remain until merges. There is no distributed exactly-once transaction.

**How does incremental loading work?** The watermark is a tuple of updated_at and event_id. PostgreSQL reads in keyset order. Ordered files defer their checkpoint until ordering has been validated. Records arriving behind the watermark require a backfill or a stronger change-capture strategy.

**Why compare-and-swap checkpoints?** A stale writer must not overwrite progress recorded by another writer. The database update checks the previous cursor. A conflict fails the attempt and can cause a replay.

**How are Kafka offsets handled?** Automatic commits and offset storage are disabled. The worker stores and commits offsets after durable writes and lineage. A rebalance or failed commit can replay messages. The demo consumes for a bounded period and reuses the pipeline consumer group.

**How do you handle poison records?** Contract failures are written to DLQ with the Bronze object key and error reason. An invalid incremental cursor stops the run because advancing safely is impossible. Operators should inspect and correct the source before replay.

## Data modeling

**Why integer cents?** Integer amounts avoid binary floating-point rounding in financial aggregation. The current contract supports one currency. A multi-currency model would need explicit exchange-rate and rounding rules.

**What is schema evolution here?** Additional fields remain in Bronze and are ignored by v1 Silver. Unsupported versions are rejected. A breaking change requires a new normalizer, migrations and compatibility tests.

**Why hash partition Silver?** All versions of an event must share a partition for replacement to work. A stable hash distributes keys across 16 partitions. The tradeoff is weaker time-based pruning.

**How is conversion calculated?** Distinct sessions with a sale divided by all distinct sessions for the UTC event day. A production funnel may require attribution windows and ordered events.

**What does lineage capture?** Each run records the Bronze object key and accepted and rejected counts in PostgreSQL. It provides batch-level traceability. It does not capture column-level provenance or implement an external lineage standard.

## Design discussion

**How would you scale the system?** Partition Kafka by a stable key, introduce independent pipeline scheduling, limit worker concurrency and move from global Gold rebuilds to partition-aware incremental models. Measure lag, throughput, retries and resource usage before choosing capacity.

**How would you secure it for multiple tenants?** Enforce storage ACLs, isolated source credentials, authenticated TLS brokers, restricted network egress and tenant-level quotas. The local shared file root is suitable only for trusted operators.

**How would you test recovery?** Inject failure after destination writes but before checkpoint or offset commit, replay, and query logical Silver rows with FINAL. Run real service integration tests and an API-to-dbt test in a disposable environment. Verify migration upgrades and observable failure states.
