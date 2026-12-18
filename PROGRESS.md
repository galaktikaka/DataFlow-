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

## Phase 3 — Data Engineering

DF-022 through DF-033 are implemented locally on stacked task branches. The current documentation branch is `docs/DF-027-data-engineering-handbook`. Task branches are listed in `docs/tasks/DF-02*` and `docs/tasks/DF-03*`. The stack includes Airflow, Kafka, PostgreSQL, MinIO, ClickHouse, dbt and Python adapters, a deterministic generator, API dispatch and scoped analytics.

### Verification

- Ruff lint and formatting and mypy on `src` passed after the final source-security changes.
- The final full pytest suite reported 51 passed and 4 skipped. The two engineering live tests and two PostgreSQL tests require disposable services.
- The generator validated 10,000, 100,000 and 1,000,000 events in memory-streaming mode. Alembic generated upgrade SQL offline.
- Lite, Full and Engineering Compose configurations validated. Docker socket access was denied, so image builds, live migrations, dbt execution and the end-to-end scenario remain unverified.
- Git fetch failed because github.com could not be resolved. The local GitHub CLI reports an invalid token. No branches or pull requests were published.
- The new integration workflow is prepared in `.github/workflows/engineering.yml` and has not run on GitHub.

### Acceptance and limitations

Run the [local runbook](docs/data-engineering/local-runbook.md) and the integration workflow before accepting this phase. Delivery is at least once. Kafka streaming is bounded, REST reads a single bounded response, Gold rebuilds globally, and the shared local file root is intended for trusted operators. Million-row end-to-end performance has not been measured.

### Next tasks

Verify the disposable stack, migrations, live service tests and API-to-dbt execution. Publish the task branches in dependency order and open PRs into `develop` when GitHub is available. Do not start the dashboard phase before acceptance.

## CI repair DF-034

The reported CI failure occurred while pulling the MinIO Docker Hub image. The local fix builds a pinned upstream MinIO release and masks generated CI keys. Compose configuration is validated. Docker image build and remote CI remain unverified in this environment.

## CodeQL repair DF-035

The two reported high-severity insecure-protocol alerts concern the REST TLS contexts in the API and worker. Both now require TLS 1.2 or newer. Local Ruff, mypy and pytest passed with 52 passed and 4 skipped. CodeQL reanalysis is pending.
