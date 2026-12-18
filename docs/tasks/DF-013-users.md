# DF-013 Users

## Goal

Allow authenticated users to view and update their display name.

## Acceptance

- The profile response excludes password hashes.
- Only the current user can update their profile.
- Blank names are rejected and profile changes are persisted.
