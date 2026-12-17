# DataFlow

DataFlow is a portfolio project for managing data ingestion pipelines. Phase 1 provides a FastAPI process, a service status page and a reproducible local environment. Product workflows and the worker are planned in the [PRD](docs/product/prd.md).

## Start with Docker

Install Docker with Compose and start the Docker daemon.

```bash
make lite
```

Open http://127.0.0.1:3000 for the status page and http://127.0.0.1:8000/docs for OpenAPI. The Lite profile does not require PostgreSQL.

```bash
make down
make full
curl http://127.0.0.1:8000/ready
```

Full mode includes PostgreSQL. Readiness reports the database connection state. The profiles share host ports and should run one at a time. Stop services with `make down`. The database volume is retained.

## Native development

Use Python 3.12 or 3.13, uv and Node.js 24.

```bash
uv sync --extra dev
uv run uvicorn dataflow.api.main:app --reload
```

In another terminal run `npm --prefix frontend ci` and `npm --prefix frontend start`.

## Checks

```bash
make check
```

The PostgreSQL integration test runs when `DATAFLOW_TEST_DATABASE_URL` points to a dedicated test database. Set `DATAFLOW_HTTP_INTEGRATION=1` to run the frontend HTTP integration test on a machine that permits local sockets.

## Repository map

```text
src/dataflow/api/             HTTP entry point
src/dataflow/infrastructure/  Dependency adapters
frontend/                     Status page and Node HTTP server
tests/                        Backend tests
docs/                         Product, architecture and operations
```

## Documentation

- [Requirements](PROJECT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)
- [Progress](PROGRESS.md)
- [Local development](docs/runbooks/local-development.md)
- [Git workflow](docs/git-workflow.md)
