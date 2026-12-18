# Contributing

## Local checks

Install Python 3.12, uv, Node.js 24 and Docker Compose. See the [local development runbook](docs/runbooks/local-development.md) for startup instructions.

```bash
uv sync --extra dev
npm --prefix frontend ci
make check
```

Set `DATAFLOW_HTTP_INTEGRATION=1` to run the frontend socket test. Set `DATAFLOW_TEST_DATABASE_URL` to a disposable PostgreSQL database to run the database integration test.

## Review

Follow the [Git workflow](docs/git-workflow.md). Use a task branch and an English Conventional Commit. Include test results, limitations, security considerations and a rollback plan in pull requests.
