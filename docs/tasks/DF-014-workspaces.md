# DF-014 Workspaces

## Goal

Create workspaces with an owner membership and manage registered members.

## Acceptance

- Workspace and owner membership are committed together.
- Users only list their own workspaces.
- Owners and admins manage membership. Only owners grant admin access.
- Duplicate memberships return a conflict.

## Technical description

Atomic workspace creation and scoped membership management.

## Tracking

- Status: Testing
- Dependency: DF-013
- Branch: `feature/DF-014-workspaces`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
