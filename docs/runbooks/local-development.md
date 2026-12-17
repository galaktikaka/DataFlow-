# Local development

## Requirements

Use Docker with Compose for the container profiles. For native development install Python 3.12, uv and Node.js 24. The commands work on Apple Silicon and Linux. The Docker daemon must be running for builds and startup.

## Compose

Optionally copy `.env.example` to `.env` and change local ports or the URL-safe database password. Keep the file outside Git.

```bash
make lite
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
```

Open http://127.0.0.1:3000 for the status page. Lite mode has no database. Readiness reports that the database is not configured.

```bash
make down
make full
curl http://127.0.0.1:8000/ready
```

Full mode starts PostgreSQL and checks connectivity. The profiles share host ports, so start only one at a time. Stop services with `make down`. The database volume is retained.

## Native development

```bash
uv sync --extra dev
uv run uvicorn dataflow.api.main:app --reload
```

In another terminal run `npm --prefix frontend start`. The web server defaults to http://127.0.0.1:3000 and proxies health checks to http://127.0.0.1:8000. Set `DATAFLOW_API_URL` to override the API address. Set `DATAFLOW_DATABASE_URL` on the API process to enable PostgreSQL readiness.

## Quality checks

```bash
make backend-check
make frontend-check
make compose-check
```

The Compose configuration check needs the Compose CLI. Building and starting containers also needs the daemon and access to image and package registries.
