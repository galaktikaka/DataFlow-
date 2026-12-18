# DF-017 Pipelines

## Goal

Persist workspace-scoped pipeline definitions linked to a source.

## Acceptance

- Editors can create a named pipeline for a source in the same workspace.
- Members can list and read definitions with bounded pagination.
- Database constraints reject cross-workspace source references.
- Pipeline definitions describe configuration only and do not execute ETL.
