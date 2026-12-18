# DF-033 PostgreSQL source projection

## Goal

Honor the source column selection when reading PostgreSQL.

## Scope

Validate identifiers and require the event ID and update timestamp for the ingestion cursor. Add a watermark index to the local demo table.

## Dependencies

DF-023 and DF-028.

## Acceptance and tests

Selected columns are quoted safely. Missing cursor columns and SQL injection attempts fail validation. Run the source security tests and verify PostgreSQL reads against a disposable database.

## Tracking

- Status: Testing
- Branch: `fix/DF-033-postgres-projection`
- Pull request: not created
- Limitations: live PostgreSQL verification remains pending.
