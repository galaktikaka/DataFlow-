# DataFlow

DataFlow is a portfolio project for reliable data ingestion and pipeline operations. It is being built as a modular Python application, with a separate worker process planned for data jobs.

> **Project status:** Foundation in progress. The initial API health endpoint is implemented. Product requirements for connectors, pipeline definitions, scheduling, and the dashboard are still open; see [PROJECT_SPEC.md](PROJECT_SPEC.md).

## Quick start

Requirements: Python 3.12 or newer and `uv`.

```bash
uv sync --extra dev
uv run uvicorn dataflow.api.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Interactive API documentation is at `/docs`, and `GET /health` reports whether the API process is responsive.

## Development checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

## Repository map

```text
src/dataflow/api/     HTTP interface
tests/                Automated tests
docs/adr/             Architecture decision records
docs/runbooks/        Local operations guides
docs/interview/       Portfolio and interview notes
```

## Documentation

- [Product requirements](PROJECT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [Roadmap](ROADMAP.md)
- [Current progress](PROGRESS.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)
