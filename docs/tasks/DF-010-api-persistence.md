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
