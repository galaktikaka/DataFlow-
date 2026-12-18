# DF-019 Audit logs

## Goal

Record workspace mutations in the same PostgreSQL transaction as the mutation.

## Acceptance

- Workspace creation, membership changes, source and pipeline creation, and run creation or cancellation have audit entries.
- Replayed run requests do not create duplicate audit entries.
- Only workspace managers can read paginated audit history.
- Entries contain identifiers and request IDs without credentials or request bodies.

## Technical description

Transactional workspace audit writes and scoped audit history.

## Tracking

- Status: Testing
- Dependency: DF-018
- Branch: `feature/DF-019-audit-logs`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
