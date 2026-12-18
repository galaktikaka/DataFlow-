# DF-023 Ingestion engine

## Goal
Process e-commerce batches with durable raw storage, validation, deduplication support and recoverable cursors.

## Scope
Implement source readers, MinIO and ClickHouse adapters, PostgreSQL checkpoint compare-and-swap, and Kafka offset acknowledgement after successful processing.

## Dependencies
DF-022 contracts. Runtime service wiring is tracked separately.

## Acceptance
- Failed writes do not advance checkpoints or Kafka offsets.
- Replay is safe with the ClickHouse versioned key.
- Invalid records go to the dead-letter store.
- Incremental file inputs must be ordered by updated_at and event_id.

## Tests
Engine replay, invalid records, ordering and Kafka acknowledgement tests pass locally. Real service integration is pending.

## Tracking
- Status: Testing
- Branch: `feature/DF-023-ingestion-engine`
- Pull request: not created
- Limitations: PostgreSQL, MinIO, Kafka and ClickHouse adapters require live integration verification.
