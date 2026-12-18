# Local development

## Docker

Start Docker Compose. Copy `.env.example` to `.env` and keep it outside Git. Generate local keys and put the results in the corresponding variables in `.env`.

```bash
openssl rand -hex 32
uv run --extra dev python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Use the first value for `DATAFLOW_JWT_SECRET` and the second for `DATAFLOW_CREDENTIAL_ENCRYPTION_KEY`. Never commit these values. The Fernet key must remain stable while encrypted credentials exist.

```bash
make full
curl http://127.0.0.1:8000/ready
```

Full mode starts PostgreSQL and applies Alembic migrations before starting the API. Open http://127.0.0.1:8000/docs. The status page is at http://127.0.0.1:3000. Use `make down` to stop services without deleting the database volume. Lite mode uses `make lite` and has no database. The profiles share ports.

CSV files in `data/` are mounted read-only into the API container. Use a relative filename in source configuration. PostgreSQL source hosts must be explicitly permitted by `DATAFLOW_POSTGRES_HOSTS`. For a source in the Compose network, configure the hostname `db` and use a separate read-only database account. REST sources require public HTTPS JSON on port 443.

## Native development

Use Python 3.12 or 3.13, uv and Node.js 24.

```bash
uv sync --extra dev
cp .env.example .env
docker compose --profile full up -d db
export DATAFLOW_DATABASE_URL='postgresql+asyncpg://dataflow:dataflow_local@127.0.0.1:5432/dataflow'
uv run alembic upgrade head
uv run uvicorn dataflow.api.main:app --reload
```

Adjust the URL if the local port or password differs. Set the two keys in `.env` before using authentication. Run the frontend separately with `npm --prefix frontend ci` and `npm --prefix frontend start`.

## API walkthrough

Register and log in using the OpenAPI UI. Copy the access token into the Bearer authorization field. Create a workspace, then create a CSV source with the following body after placing a synthetic CSV file at `data/sample.csv`.

```json
{"name":"Sample","kind":"csv","config":{"path":"sample.csv"}}
```

Create a pipeline with `name` and the returned `source_id`. Submit a run with a unique `Idempotency-Key` header. The API returns a queued record. Cancel it through the run endpoint. No worker executes it.

## Checks and migrations

```bash
make backend-check
make frontend-check
make compose-check
```

For integration tests, create a separate PostgreSQL database whose name ends in `_test`. Never point tests at a production database.

```bash
docker compose --profile full exec db createdb -U dataflow dataflow_test
export DATAFLOW_TEST_DATABASE_URL='postgresql+asyncpg://dataflow:dataflow_local@127.0.0.1:5432/dataflow_test'
export DATAFLOW_DATABASE_URL="$DATAFLOW_TEST_DATABASE_URL"
uv run alembic upgrade head
uv run pytest
```

The CI migration round trip downgrades only its disposable database. Do not downgrade a database containing valuable data. Integration tests create synthetic records and remove their own test data.
