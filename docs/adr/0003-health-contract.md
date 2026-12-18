# ADR 0003 — Health and readiness

- Status: Accepted

## Context

A running HTTP process and a reachable database are different operational signals.

## Decision

Expose /health for process liveness and /ready for dependency readiness. When no database URL is configured, readiness reports that the database is not configured. When configured, run a bounded PostgreSQL query and return 503 on failure.

## Consequences

Lite mode can start without PostgreSQL. Full mode can detect a database outage. Readiness does not validate schema migrations or future worker health.
