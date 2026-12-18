# DF-015 Connectors

## Goal

Provide an extensible, read-only source validation and preview interface.

## Acceptance

- CSV reads bounded rows inside a configured root.
- PostgreSQL uses read-only transactions and an explicit host allowlist.
- HTTPS validates public addresses, pins the connection to a checked address and rejects redirects.
- Credentials are separate from source configuration. Preview limits are enforced.

The adapters do not execute pipelines.
