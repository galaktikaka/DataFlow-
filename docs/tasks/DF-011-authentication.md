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

## Technical description

Argon2 password verification, signed JWTs and transactional refresh rotation.

## Tracking

- Status: Testing
- Dependency: DF-010
- Branch: `feature/DF-011-authentication`
- Pull request: not created
- Verification: run the relevant pytest suite and the PostgreSQL integration checks in CI.
- Limitations: live PostgreSQL integration and remote CI require verification before acceptance.
