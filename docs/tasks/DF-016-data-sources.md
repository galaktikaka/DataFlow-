# DF-016 Data sources

## Goal

Manage workspace-scoped source definitions and preview them safely.

## Acceptance

- Only editors and above can create sources.
- Source configurations accept only connector-declared fields.
- Credentials are encrypted before storage and are absent from responses.
- Lists are paginated and filterable by connector kind.
- Previews require workspace membership and are limited to 100 rows.

## Technical description

Scoped source persistence and encrypted credential storage.

## Tracking

- Status: Testing
- Dependency: DF-015
- Branch: `feature/DF-016-data-sources`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
