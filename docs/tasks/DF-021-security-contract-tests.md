# DF-021 Security contract tests

## Goal

Verify real security adapters and safe HTTP errors without external services.

## Technical description

Test JWT signature, issuer, expiry and token type validation, Fernet encryption and key failures, Argon2 verification, and HTTP error redaction.

## Dependencies

DF-010 through DF-020. This test branch follows the unmerged Backend Core stack.

## Acceptance

- Invalid or expired JWTs are rejected.
- Credential encryption round-trips and rejects a different key.
- Password verification uses Argon2.
- Invalid requests do not expose submitted secrets and request IDs are handled safely.

## Expected tests

Run `make backend-check`.

## Tracking

- Status: Testing
- Branch: `test/DF-021-security-contract-tests`
- Pull request: not created
- Limitations: PostgreSQL concurrency tests and remote CI still require access.
