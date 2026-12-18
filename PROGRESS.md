# Progress

## Phase 1 — System Design & Project Bootstrap

DF-001 through DF-006 have local commits on stacked branches ending at `chore/DF-006-ci-pipeline`. Phase 1 acceptance remains pending full startup and CI verification.

## Phase 2 — Backend Core

DF-010 through DF-019 are implemented on stacked local task branches. See the [task plan](docs/planning/backend-core.md). The API covers identity, workspace access, sources, pipeline definitions, queued run requests and audit history. There is no ETL executor.

## Verification

- Python 3.12.13 passed Ruff lint and formatting, mypy and 21 pytest tests.
- Two PostgreSQL tests were skipped without a dedicated test database.
- Alembic generated the upgrade SQL successfully in offline mode.
- Compose Lite and Full configuration validation passed.
- The API import error caused by a class method shadowing the built-in list type was fixed. The user subsequently reported healthy API and PostgreSQL containers.
- Docker socket access is denied in the agent environment. Full startup and live migration verification remain pending on the user's machine.
- The user reported successful GitHub login on the Mac. The agent environment cannot resolve GitHub or validate its token. Publication and PR creation remain unverified.

## Governance follow-up

DF-020 is in progress on `chore/DF-020-engineering-governance`, based on the unmerged Backend Core stack. Task records, PR drafts, issue planning and locked release checks are updated. The latest backend fix before this task is `1bd607e`.

The user reported healthy API and PostgreSQL containers and a successful GitHub login on the Mac. The agent environment still reports an invalid GitHub token, DNS failure and denied Docker socket access. No remote publication was verified.

Reproduce local checks with `make backend-check`, `make compose-check` and `make frontend-check`. Run the PostgreSQL integration suite as described in the local development runbook.

## Security contract checks

DF-021 adds real JWT, Fernet, Argon2 and HTTP error tests on `test/DF-021-security-contract-tests`. Ruff and mypy passed. Pytest reported 25 passed and 2 skipped. The skipped tests require a dedicated PostgreSQL database. Docker access and GitHub fetch remain blocked in the agent environment.

## Acceptance

Run the supported Python checks, disposable PostgreSQL migration round trip and integration suite, both Compose profiles and CI before accepting this phase. The original worktree with pre-existing changes was preserved separately. Publish the task branches and open draft PRs in dependency order once GitHub access is available.
