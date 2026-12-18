# DF-016 Data sources

## Goal

Manage workspace-scoped source definitions and preview them safely.

## Acceptance

- Only editors and above can create sources.
- Source configurations accept only connector-declared fields.
- Credentials are encrypted before storage and are absent from responses.
- Lists are paginated and filterable by connector kind.
- Previews require workspace membership and are limited to 100 rows.
