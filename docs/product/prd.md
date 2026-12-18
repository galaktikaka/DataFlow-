# DataFlow product requirements

## Problem

Teams need a reliable way to register data sources, define ingestion pipelines and inspect the state of each run. DataFlow is a portfolio system that demonstrates the engineering behind those operations with synthetic data.

## Users

- Workspace owners manage access and configuration.
- Editors maintain source and pipeline definitions and request runs.
- Viewers inspect definitions and run history.

## Goals

- Keep workspace data isolated by membership.
- Make pipeline requests observable and safe to retry.
- Keep credentials out of responses and logs.
- Provide a reproducible local environment on ARM64 and x86-64.

## Phase 1 acceptance

- A contributor can start the API and status page in Lite mode.
- Full mode adds PostgreSQL and exposes dependency readiness.
- The API publishes liveness and readiness contracts.
- Architecture, data model, API contracts and decisions are documented.
- Local checks and CI cover the delivered foundation.

## MVP after Phase 1

- Registration, login, refresh rotation and workspace membership with roles.
- Workspace scoped source and pipeline definitions with encrypted credentials.
- Create idempotent queued run records and inspect audit history.
- Validate and preview a bounded set of synthetic source records.

A queued record represents an accepted request. Execution requires a later worker milestone.

## Additional capabilities

- PostgreSQL and HTTPS source adapters and a local CSV preview adapter.
- Filtering, pagination and structured request logs.

## Future improvements

- Worker execution, destinations, retry and recovery policies.
- Scheduling, richer dashboard, metrics and alerting.
- Deployment automation and operational controls after local behavior is validated.

## Success measures

Phase 1 is complete when the documented startup and health checks work in both profiles and the quality checks pass. Later milestones require integration tests against PostgreSQL and explicit acceptance criteria for each capability.
