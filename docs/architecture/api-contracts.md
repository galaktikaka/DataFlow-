# API contracts

## Implemented in Phase 1

| Method | Path | Response | Meaning |
| --- | --- | --- | --- |
| GET | /health | 200 {"status":"ok"} | API process responds |
| GET | /ready | 200 {"status":"ready","database":"not_configured"} | Lite mode has no database dependency |
| GET | /ready | 200 {"status":"ready","database":"connected"} | Configured PostgreSQL accepts a query |
| GET | /ready | 503 {"status":"unavailable","database":"unreachable"} | Configured PostgreSQL cannot be queried |

These endpoints are public and return no connection details. Readiness uses a bounded database connection and query timeout. Full mode requires a database URL.

## Proposed product API

These routes are design contracts for later milestones. They are not available in Phase 1.

| Method | Path | Auth | Success |
| --- | --- | --- | --- |
| POST | /api/v1/auth/register | Public | 201 user and initial workspace |
| POST | /api/v1/auth/login | Public | 200 access and refresh tokens |
| POST | /api/v1/auth/refresh | Refresh token | 200 rotated tokens |
| GET | /api/v1/users/me | Bearer | 200 user profile |
| GET, POST | /api/v1/workspaces | Bearer | 200 list or 201 workspace |
| GET, POST | /api/v1/workspaces/{id}/members | Admin | 200 list or 201 membership |
| GET, POST | /api/v1/workspaces/{id}/data-sources | Member, editor for writes | 200 page or 201 source |
| POST | /api/v1/workspaces/{id}/data-sources/{source_id}/preview | Member | 200 bounded preview |
| GET, POST | /api/v1/workspaces/{id}/pipelines | Member, editor for writes | 200 page or 201 pipeline |
| POST | /api/v1/workspaces/{id}/pipelines/{pipeline_id}/runs | Editor | 202 queued run |
| GET | /api/v1/workspaces/{id}/runs | Member | 200 page |
| GET | /api/v1/workspaces/{id}/audit-logs | Admin | 200 page |

Use bearer access tokens, bounded pagination with limit and offset, and an Idempotency-Key header for run creation. Reusing a key for another pipeline returns 409. Workspace membership is checked on every scoped operation. Errors use an error object with code, message and request_id. Validate request bodies with Pydantic and return safe messages without credentials.

## Example future run request

```http
POST /api/v1/workspaces/{id}/pipelines/{pipeline_id}/runs
Authorization: Bearer <access-token>
Idempotency-Key: <client-generated-key>
```

A 202 response confirms a durable queued record. It does not confirm execution.
