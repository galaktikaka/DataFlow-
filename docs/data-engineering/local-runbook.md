# Local Data Engineering runbook

## Start

Use Docker Compose, Python 3.12 and uv. The engineering profile adds Airflow, Kafka, MinIO and ClickHouse to Full. Image builds and live startup require a working Docker daemon.

~~~bash
uv sync --extra dev
cp .env.example .env
openssl rand -hex 32
uv run python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
~~~

Put the generated values in `DATAFLOW_JWT_SECRET` and `DATAFLOW_CREDENTIAL_ENCRYPTION_KEY` in the untracked `.env`. Keep the encryption key stable. For the optional PostgreSQL demo set `DATAFLOW_POSTGRES_HOSTS=db` in `.env`. For REST set `DATAFLOW_REST_HOSTS` to a comma-separated list of trusted public HTTPS hostnames. Local default credentials are for development only.

~~~bash
docker compose -f docker-compose.yml -f compose.engineering.yml \
  --profile full --profile engineering up --build -d
docker compose -f docker-compose.yml -f compose.engineering.yml \
  --profile full --profile engineering ps -a
curl --fail http://127.0.0.1:8000/ready
~~~

Open [API docs](http://127.0.0.1:8000/docs), [Airflow](http://127.0.0.1:8080) or [MinIO](http://127.0.0.1:9001). Airflow's local user is `dataflow` with `DATAFLOW_AIRFLOW_PASSWORD` or the local default `dataflow_local`. The DAG must be visible and unpaused. Inspect scheduler and API logs if it is missing. The first image build downloads dependencies. MinIO is built locally from the pinned upstream Go release because the previous Docker Hub tag could not be pulled. The first compilation can take several minutes.

## Generate and execute

Generate a synthetic NDJSON file. The command refuses to overwrite an existing file. Supported counts are 10000, 100000 and 1000000.

~~~bash
PYTHONPATH=engineering uv run python -m dataflow_etl.generator \
  --count 10000 --seed 42 --output data/demo.ndjson
~~~

Use the API docs to register, log in and authorize with the access token. Create a workspace, then a data source with this JSON.

~~~json
{"name":"E-commerce demo","kind":"json","config":{"path":"demo.ndjson"}}
~~~

Create a pipeline with `{"name":"E-commerce","source_id":"<source UUID>"}`. Create a run with `POST /api/v1/workspaces/{workspace}/pipelines/{pipeline}/runs` and a unique `Idempotency-Key` header. The returned run is queued. Execute it with `POST /api/v1/workspaces/{workspace}/runs/{run}/execute` and a JSON body such as `{"mode":"full"}`. Poll `GET .../runs/{run}` until it succeeds or fails. Inspect `GET .../runs/{run}/lineage` and `GET .../analytics/sales?pipeline_id={pipeline}`. Other metric names are revenue, average_order, conversion, returns, activity and popularity.

For incremental runs create a new run and execute with `{"mode":"incremental"}`. Repeating a full load or replaying an incremental batch preserves logical Silver keys. Backfill uses `{"mode":"backfill","start":"2024-01-01T00:00:00Z","end":"2024-01-02T00:00:00Z"}`. Stream mode uses a Kafka source and `{"mode":"stream","max_seconds":30}`.

## Optional source seeding

The demo seeder writes synthetic data into the selected local service. Run it inside the scheduler container after generating the file. The PostgreSQL command creates or updates `ecommerce_events` in the specified database. Use a dedicated demo database and a read-only account for source registration. The following example uses the local metadata database only for convenience.

~~~bash
docker compose -f docker-compose.yml -f compose.engineering.yml \
  --profile full --profile engineering exec \
  -e DATAFLOW_DEMO_POSTGRES_DSN=postgresql://dataflow:dataflow_local@db:5432/dataflow \
  airflow-scheduler python -m dataflow_etl.seed_demo postgres /data/sources/demo.ndjson
~~~

Register a PostgreSQL source with host `db`, database `dataflow`, table `ecommerce_events`, and `tls:false` for the local Compose network. Supply the database user and password in the credentials object. Never reuse this account in production.

For S3, create the `dataflow-input` bucket in the MinIO console first. For Kafka the seeder creates the workspace topic if absent. Replace the placeholder with the workspace UUID.

~~~bash
docker compose -f docker-compose.yml -f compose.engineering.yml \
  --profile full --profile engineering exec airflow-scheduler \
  python -m dataflow_etl.seed_demo s3 /data/sources/demo.ndjson \
  --workspace WORKSPACE_UUID --key demo.ndjson

docker compose -f docker-compose.yml -f compose.engineering.yml \
  --profile full --profile engineering exec airflow-scheduler \
  python -m dataflow_etl.seed_demo kafka /data/sources/demo.ndjson \
  --workspace WORKSPACE_UUID --topic ecommerce
~~~

Register S3 with `{"kind":"s3","config":{"key":"demo.ndjson"},"name":"S3 demo"}` or Kafka with `{"kind":"kafka","config":{"topic":"ecommerce"},"name":"Kafka demo"}`. These source registrations do not preview remote data.

## Verification and troubleshooting

~~~bash
make backend-check
docker compose -f docker-compose.yml -f compose.engineering.yml \
  --profile full --profile engineering config --quiet
docker compose -f docker-compose.yml -f compose.engineering.yml \
  --profile full --profile engineering logs airflow-scheduler api-full
~~~

The opt-in API end-to-end test creates synthetic users, workspaces, runs and data in the target stack. Use an isolated disposable stack and a generated sample file.

~~~bash
DATAFLOW_E2E_TESTS=1 DATAFLOW_TEST_API_URL=http://127.0.0.1:8000 \
  DATAFLOW_TEST_SAMPLE_PATH=demo.ndjson \
  PYTHONPATH=engineering uv run pytest engineering/tests/test_live_api.py -v
~~~

The service integration test requires a migrated PostgreSQL database ending in `_test`, a dedicated existing MinIO bucket, ClickHouse with the Silver DDL and a disposable Kafka broker. Run it inside a network that can resolve the services. It creates synthetic rows and a Kafka topic. Set the following environment variables for that test process.

| Variable | Example inside Compose |
| --- | --- |
| DATAFLOW_ENGINEERING_TESTS | 1 |
| DATAFLOW_TEST_METADATA_DSN | postgresql://dataflow:YOUR_PASSWORD@db:5432/dataflow_test |
| DATAFLOW_TEST_CLICKHOUSE_URL | http://clickhouse:8123 |
| DATAFLOW_TEST_CLICKHOUSE_USER | dataflow |
| DATAFLOW_TEST_CLICKHOUSE_PASSWORD | Local ClickHouse password |
| DATAFLOW_TEST_S3_ENDPOINT | http://minio:9000 |
| DATAFLOW_TEST_S3_ACCESS_KEY | Local MinIO access key |
| DATAFLOW_TEST_S3_SECRET_KEY | Local MinIO secret key |
| DATAFLOW_TEST_S3_BUCKET | Dedicated test bucket |
| DATAFLOW_TEST_KAFKA_BOOTSTRAP | kafka:9092 |

Install `engineering/requirements.txt` and pytest in the test environment. Run `pytest engineering/tests/test_live_services.py -v` with `PYTHONPATH=engineering`. Prepare the test database with `alembic upgrade head` using its SQLAlchemy async URL. Never point tests at a production system. The test leaves synthetic objects and topics for inspection.

Stop without deleting volumes using the same Compose files and profiles with `down`. Do not delete volumes containing data you need.

## Publish task branches

After local acceptance, authenticate with `gh auth login` and confirm `gh auth status`. The publication script verifies the origin, clean working tree and remote develop branch before pushing task branches and creating draft PRs.

~~~bash
bash scripts/publish_engineering.sh --publish
~~~

The tasks are stacked. Draft PRs initially target develop and can include earlier unmerged work. Review in dependency order and recheck each diff after its predecessors merge. The script does not merge PRs or change repository settings. Synchronize planned issues with `uv run python scripts/sync_github_plan.py --plan engineering --apply` after confirming the repository and GitHub access.
