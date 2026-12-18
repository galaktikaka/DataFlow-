# DF-025 Engineering API

## Goal
Dispatch authorized workspace runs to Airflow and read Gold analytics and lineage.

## Scope
Add immutable execution requests, workspace-scoped endpoints, source registrations, Airflow and ClickHouse HTTP adapters, and batch lineage persistence.

## Dependencies
DF-022 through DF-024.

## Acceptance
- Only workspace writers can dispatch a queued run.
- Repeated dispatch uses the same Airflow run ID and rejects changed options.
- Readers can query only their workspace and pipeline analytics and lineage.
- Kafka and S3 names are workspace-relative. Remote reads occur in the worker.

## Tests
Run Ruff, mypy and pytest. Live service acceptance remains pending.

## Tracking
- Status: Testing
- Branch: `feature/DF-025-engineering-api`
- Pull request: not created
- Limitations: Airflow and ClickHouse endpoints require an enabled engineering deployment.
