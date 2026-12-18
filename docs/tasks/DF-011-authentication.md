# DF-011 Authentication

## Goal

Register users and issue short-lived access tokens with single-use refresh tokens.

## Acceptance

- Passwords are hashed with Argon2 off the event loop.
- JWT validation checks issuer, expiry and token type.
- Refresh rotation serializes on the family row. Reuse revokes the family.
- Registration handles concurrent duplicate emails.

## Verification

Run authentication unit tests and PostgreSQL rotation integration tests. JWT signing requires a configured secret of at least 32 characters.
