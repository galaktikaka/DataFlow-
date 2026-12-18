# DataFlow product specification

See the [PRD](docs/product/prd.md) for product goals, users and scope.

Backend Core covers registration, login and refresh rotation, workspace membership, source validation and preview, pipeline definitions, idempotent queued run requests and audit history. The [API contracts](docs/architecture/api-contracts.md) describe the implemented routes.

The Data Engineering milestone adds Airflow execution, Medallion storage, incremental and backfill modes, Kafka microbatches and seven analytics marts. A queued run requires an explicit execution request. Live acceptance remains pending. See [Data Flow](docs/data-engineering/data-flow.md).
