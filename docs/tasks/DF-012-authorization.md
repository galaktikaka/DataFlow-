# DF-012 Authorization

## Goal

Enforce workspace membership and role permissions on the server.

## Acceptance

- Owners and admins can manage members.
- Editors can write workspace resources. Viewers can read them.
- Non-members receive a not-found response for workspace resources.
- Role policy and cross-workspace denial have unit tests.
