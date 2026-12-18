# ADR 0005 — Identity and workspace security

## Decision

Use Argon2 password hashes and short-lived HS256 access JWTs with a required operator-provided signing secret. Store only hashes of refresh token identifiers. Serialize rotation by locking the token family row. Reuse revokes the family. Access tokens expire independently.

Check workspace membership on every scoped use case. Enforce workspace-local source and pipeline references with composite database foreign keys. Encrypt source credentials using an operator-provided Fernet key. Keep secrets separate from public connector configuration.

## Consequences

Operators must provision and protect both keys. Changing the encryption key requires a planned re-encryption procedure. Access tokens cannot be individually revoked before expiry. Add rate limiting, key rotation and session management before public deployment.
