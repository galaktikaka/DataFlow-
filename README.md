# DataFlow

DataFlow manages data sources, pipeline definitions and run requests. The backend implements identity, workspace RBAC, encrypted source credentials and audit history. Run requests are durable records. An ETL worker is not implemented.

## Start with Docker

Start Docker, copy `.env.example` to `.env` and configure the two keys as described in the [development runbook](docs/runbooks/local-development.md).

```bash
cp .env.example .env
make full
curl http://127.0.0.1:8000/ready
```

Open http://127.0.0.1:8000/docs for the API and http://127.0.0.1:3000 for the status page. Full mode runs migrations at startup. Lite mode provides health endpoints without PostgreSQL.

```bash
make down
make lite
```

## Development

Use Python 3.12 or 3.13, uv and Node.js 24.

```bash
uv sync --extra dev
uv run uvicorn dataflow.api.main:app --reload
make check
```

## Documentation

- [Requirements](PROJECT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [API contracts](docs/architecture/api-contracts.md)
- [Roadmap](ROADMAP.md)
- [Progress](PROGRESS.md)
- [Git workflow](docs/git-workflow.md)
- [Backend interview preparation](docs/interview/backend-architecture.md)
