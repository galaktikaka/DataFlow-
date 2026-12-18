# DF-024 Airflow and analytics platform

## Goal
Orchestrate ingestion and build ClickHouse marts with Airflow and dbt.

## Scope
Provide an opt-in Compose overlay for Airflow, Kafka, MinIO and ClickHouse, the Airflow DAG, runtime wiring and seven dbt marts.

## Dependencies
DF-023 ingestion adapters. DF-025 supplies the API dispatch and execution request table.

## Acceptance
- Compose configuration resolves for full and engineering profiles.
- Airflow triggers ingestion followed by dbt build and records terminal state.
- dbt tests validate the normalized event key and contract.

## Tests
Compose config and Python checks locally. Service builds and live dbt execution require a Docker host.

## Tracking
- Status: Testing
- Branch: `feature/DF-024-airflow-platform`
- Pull request: not created
- Limitations: live services and image builds have not been verified.
