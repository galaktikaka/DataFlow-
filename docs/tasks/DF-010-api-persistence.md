# DF-010 API and persistence foundation

## Goal

Provide a versioned backend foundation with reproducible PostgreSQL schema changes.

## Scope

- Async SQLAlchemy 2 engine and session factory.
- Alembic migration for workspace-scoped records and database constraints.
- Liveness, readiness, request IDs, structured logging and safe errors.

## Acceptance

- Migrations apply and downgrade on a disposable PostgreSQL database.
- Health and readiness endpoints report their actual state.
- Request validation does not echo secrets.

## Verification

Run the migration and API tests described in the development runbook.

## Technical description

Async SQLAlchemy sessions, Alembic schema and HTTP error handling.

## Tracking

- Status: Testing
- Dependency: Phase 1 foundation
- Branch: `feature/DF-010-api-persistence`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
