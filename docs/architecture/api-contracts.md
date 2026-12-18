# API contracts

The OpenAPI schema is served at `/openapi.json` and the interactive UI at `/docs`.

## Operations

| Method | Path | Result |
| --- | --- | --- |
| GET | /health | 200 process liveness |
| GET | /ready | 200 connected or not_configured, 503 unreachable |
| GET | /api/v1/connectors | 200 registered connector kinds, bearer required |

Readiness checks connectivity only. It does not certify migration state.

## Identity

| Method | Path | Body | Result |
| --- | --- | --- | --- |
| POST | /api/v1/auth/register | email, display_name, password | 201 user |
| POST | /api/v1/auth/login | email, password | 200 token pair |
| POST | /api/v1/auth/refresh | refresh_token | 200 rotated token pair |
| GET | /api/v1/users/me | none | 200 current user |
| PATCH | /api/v1/users/me | display_name | 200 updated user |

Passwords require 12–128 characters at registration. Token pairs contain `access_token`, `refresh_token`, `token_type` and `expires_in` in seconds. Send access tokens as `Authorization: Bearer <token>`. Reusing a consumed refresh token revokes its entire refresh family. Already issued access tokens remain valid until expiry unless the user is disabled.

## Workspace resources

All paths below start with `/api/v1`. The workspace prefix is `/workspaces/{workspace_id}`.

| Method | Path | Body or query | Result |
| --- | --- | --- | --- |
| POST | /workspaces | name | 201 workspace |
| GET | /workspaces | limit, offset | 200 page |
| GET | {workspace}/members | limit, offset | 200 page, manager |
| POST | {workspace}/members | email, role | 201 membership, manager |
| POST | {workspace}/data-sources | name, kind, config, credentials | 201 source, writer |
| GET | {workspace}/data-sources | limit, offset, kind | 200 page, reader |
| GET | {workspace}/data-sources/{source_id}/preview | limit | 200 items and limit, reader |
| POST | {workspace}/pipelines | name, source_id | 201 definition, writer |
| GET | {workspace}/pipelines | limit, offset, name | 200 page, reader |
| GET | {workspace}/pipelines/{pipeline_id} | none | 200 definition, reader |
| POST | {workspace}/pipelines/{pipeline_id}/runs | Idempotency-Key header | 202 run, writer |
| GET | {workspace}/runs | limit, offset, status, pipeline_id | 200 page, reader |
| GET | {workspace}/runs/{run_id} | none | 200 run, reader |
| POST | {workspace}/runs/{run_id}/cancel | none | 200 cancelled run, writer |
| GET | {workspace}/audit-logs | limit, offset, action | 200 page, manager |

Pages contain `items`, `total`, `limit` and `offset`. Limits range from 1 to 100 and default to 50. Preview defaults to 20. Filters match exact values. Workspace roles are owner, admin, editor and viewer. Owners and admins manage membership. Only owners may grant admin, and the API cannot grant ownership. Editors can write resources. Viewers can read and preview. Nonmembers receive 404 for workspace resources.

Run creation requires a visible ASCII idempotency key of 1–128 characters. The same workspace, key, pipeline and actor return the same record. Conflicting reuse returns 409. Only queued runs can be cancelled. A repeated cancellation returns the cancelled record. A 202 response records a queue request and does not execute ETL.

## Source configuration

| Kind | Config | Credentials |
| --- | --- | --- |
| csv | `{"path":"sample.csv"}` relative to CSV root | none |
| postgres | host, port, database, table, optional columns and tls | user, password |
| rest | `{"url":"https://example.com/data"}` | optional authorization or x-api-key |

Source creation validates connectivity and a bounded preview where applicable. PostgreSQL hosts require an operator allowlist. REST requires a public HTTPS address on port 443 and a JSON object array or an object containing an items array. Credentials are excluded from responses. Example domains are placeholders.

## Errors

Errors have the shape `{"error":{"code":"...","message":"...","request_id":"..."}}`. Responses include `X-Request-ID`. A valid supplied ID is preserved. Validation failures omit submitted values. Common statuses are 401, 403, 404, 409, 422 and 503.

## Optional Data Engineering API

These endpoints require the engineering profile. All paths are under `/api/v1/workspaces/{workspace}`.

| Method | Path | Input | Access |
| --- | --- | --- | --- |
| POST | /runs/{run}/execute | mode, optional batch_size, start, end, max_seconds | writer |
| GET | /runs/{run}/lineage | limit, offset | reader |
| GET | /analytics/{metric} | pipeline_id, limit, offset | reader |

Execution returns the run ID and deterministic Airflow DAG run ID. Repeating the same options reuses the request. Changing options returns 409. Modes are full, incremental, backfill and stream. Backfill requires timezone-aware start and end. Stream requires a Kafka source. Metrics are sales, revenue, average_order, conversion, returns, activity and popularity. Analytics and lineage return items, limit and offset.

With the engineering profile enabled, additional source kinds are JSON with a relative path, S3 with a workspace-relative key and Kafka with a logical topic. See the [runbook](../data-engineering/local-runbook.md).
