# DF-035 REST TLS minimum

## Goal
Resolve CodeQL alerts 1 and 2 for insecure TLS protocols.

## Scope and dependencies
Require TLS 1.2 or newer in API and worker REST connections. Depends on DF-030.

## Acceptance and tests
Verify both contexts set the minimum version and retain hostname verification. Run Ruff, mypy and pytest. Confirm CodeQL on GitHub.

## Tracking
- Status: Testing
- Branch: `fix/DF-035-rest-tls-minimum`
- Pull request: included in DF-034 for CI reanalysis
- Limitations: CodeQL reanalysis is pending.
