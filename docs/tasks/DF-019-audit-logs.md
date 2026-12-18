# DF-019 Audit logs

## Goal

Record workspace mutations in the same PostgreSQL transaction as the mutation.

## Acceptance

- Workspace creation, membership changes, source and pipeline creation, and run creation or cancellation have audit entries.
- Replayed run requests do not create duplicate audit entries.
- Only workspace managers can read paginated audit history.
- Entries contain identifiers and request IDs without credentials or request bodies.
