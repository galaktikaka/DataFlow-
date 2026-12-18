# ADR 0007 — Airflow and Medallion processing

## Status

Accepted for the local Data Engineering milestone.

## Decision

Use Airflow for DAG scheduling, task retries and execution state. Store source batches in MinIO Bronze, normalized events in ClickHouse Silver, and dbt-built analytical tables in ClickHouse Gold. Keep execution requests, checkpoints and lineage in PostgreSQL. Kafka provides bounded microbatch streaming.

## Consequences

The system is at least once. Stable event IDs and monotonic source versions allow logical deduplication in ClickHouse. PostgreSQL compare-and-swap checkpoints and explicit Kafka commits follow durable writes. A crash can replay writes. The local deployment serializes DAG runs and rebuilds Gold globally. This limits throughput and does not provide atomic publication of all marts.
