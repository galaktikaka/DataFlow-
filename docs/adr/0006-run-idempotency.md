# ADR 0006 — Durable run requests

## Decision

Persist queued run requests in PostgreSQL. A unique constraint on workspace and idempotency key arbitrates concurrent inserts. Compare the stored pipeline and actor on conflict. Record the audit event in the same transaction as the mutation. Lock the run row when cancelling.

## Consequences

Retries return the original record. A conflicting request returns 409. Cancellation applies only to queued records. A future worker must define claiming, recovery, delivery and destination-write semantics. This phase performs no ETL.
