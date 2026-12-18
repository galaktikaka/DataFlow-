# DF-015 Connectors

## Goal

Provide an extensible, read-only source validation and preview interface.

## Acceptance

- CSV reads bounded rows inside a configured root.
- PostgreSQL uses read-only transactions and an explicit host allowlist.
- HTTPS validates public addresses, pins the connection to a checked address and rejects redirects.
- Credentials are separate from source configuration. Preview limits are enforced.

The adapters do not execute pipelines.

## Technical description

Bounded CSV, PostgreSQL and HTTPS source adapters.

## Tracking

- Status: Testing
- Dependency: DF-014
- Branch: `feature/DF-015-connectors`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
