# Local development

## Start the API

```bash
uv sync --extra dev
uv run uvicorn dataflow.api.main:app --reload
```

Check `GET /health` at `http://127.0.0.1:8000/health`. OpenAPI documentation is available at `/docs`.

## Run checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

The foundation API has no database dependency. Product services will be documented here when they are introduced.
