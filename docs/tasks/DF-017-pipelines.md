# DF-017 Pipelines

## Goal

Persist workspace-scoped pipeline definitions linked to a source.

## Acceptance

- Editors can create a named pipeline for a source in the same workspace.
- Members can list and read definitions with bounded pagination.
- Database constraints reject cross-workspace source references.
- Pipeline definitions describe configuration only and do not execute ETL.

## Technical description

Workspace-local pipeline definitions and source references.

## Tracking

- Status: Testing
- Dependency: DF-016
- Branch: `feature/DF-017-pipelines`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
