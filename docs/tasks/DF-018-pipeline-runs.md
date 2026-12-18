# DF-018 Pipeline runs

## Goal

Record and manage queued run requests with safe retries.

## Acceptance

- A run request requires an Idempotency-Key and a workspace-local pipeline.
- Concurrent requests with the same key and payload return the same record.
- Reusing a key for another pipeline or actor returns a conflict.
- Members can inspect paginated run history. Editors can cancel queued runs.

A 202 response records a queued request. It does not execute ETL.

## Technical description

Unique idempotency keys, queued records and cancellation.

## Tracking

- Status: Testing
- Dependency: DF-017
- Branch: `feature/DF-018-pipeline-runs`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
