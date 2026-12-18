# DF-022 E-commerce data contracts

## Goal
Provide deterministic synthetic source data and a versioned event contract.

## Scope
Generate 10,000, 100,000 or 1,000,000 NDJSON events without loading the whole dataset into memory. Validate and normalize required fields and UTC timestamps.

## Dependencies
Backend Core on the current stacked branch. Its PostgreSQL acceptance tests remain unverified.

## Acceptance
- Identical seed and count produce identical records.
- Invalid required fields and unsupported versions are rejected.
- Unknown additive fields are accepted and ignored by v1 normalization.
- No real personal data is generated.

## Tests
Run `pytest engineering/tests/test_contracts.py`.

## Tracking
- Status: Testing
- Branch: `feature/DF-022-data-contracts`
- Pull request: not created
- Limitations: v1 supports USD and view, sale and return events only.
