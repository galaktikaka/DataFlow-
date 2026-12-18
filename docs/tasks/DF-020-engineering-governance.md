# DF-020 Engineering governance

## Goal

Make task tracking, review and publication reproducible for Backend Core.

## Scope

Record task metadata, prepare a deduplicated GitHub issue plan, align review documents and document the locked dependency workflow.

## Dependencies

DF-010 through DF-019 are stacked locally. This task follows their current branch until the stack is reviewed.

## Acceptance

- Task records identify branches, status and verification limitations.
- The issue plan can be previewed without contacting GitHub.
- PR drafts cover security, database changes, verification and rollback.
- Local quality checks pass.

## Expected tests

Ruff, formatting, mypy, pytest and issue plan preview.

## Tracking

- Status: Testing
- Branch: `chore/DF-020-engineering-governance`
- Pull request: not created
- Limitations: GitHub and Docker access are unavailable in the agent environment.
