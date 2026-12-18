# DF-013 Users

## Goal

Allow authenticated users to view and update their display name.

## Acceptance

- The profile response excludes password hashes.
- Only the current user can update their profile.
- Blank names are rejected and profile changes are persisted.

## Technical description

Authenticated profile reads and display-name updates.

## Tracking

- Status: Testing
- Dependency: DF-012
- Branch: `feature/DF-013-users`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
