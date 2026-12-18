# DF-012 Authorization

## Goal

Enforce workspace membership and role permissions on the server.

## Acceptance

- Owners and admins can manage members.
- Editors can write workspace resources. Viewers can read them.
- Non-members receive a not-found response for workspace resources.
- Role policy and cross-workspace denial have unit tests.

## Technical description

Workspace role policy and membership checks in application use cases.

## Tracking

- Status: Testing
- Dependency: DF-011
- Branch: `feature/DF-012-authorization`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
