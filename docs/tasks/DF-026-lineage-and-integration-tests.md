# DF-026 Integration verification

## Goal
Verify recovery and deduplication against disposable services.

## Scope
Add opt-in PostgreSQL, MinIO, ClickHouse and Kafka tests, HTTP adapter tests and a lineage failure recovery test.

## Dependencies
DF-025.

## Acceptance
- A failed checkpoint is replayed without duplicate logical Silver rows.
- Kafka offsets are committed after durable writes.
- Tests require an explicitly selected disposable environment.
- File incremental checkpoints are deferred until the entire input order is validated.

## Tests
Ruff, mypy and pytest pass locally. Live service tests require a dedicated stack and remain skipped here.

## Tracking
- Status: Testing
- Branch: `feature/DF-026-lineage-and-integration-tests`
- Pull request: not created
- Limitations: live services and Airflow execution are unverified.
