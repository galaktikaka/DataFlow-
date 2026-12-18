# System architecture

DataFlow is a modular monolith. HTTP adapters call application use cases through injected ports. Domain rules have no dependency on FastAPI or SQLAlchemy. Infrastructure implements PostgreSQL repositories, security capabilities and source connectors.

## Design documents

- [C4 views](docs/architecture/c4.md)
- [Physical data model](docs/architecture/data-model.md)
- [Backend boundaries](docs/architecture/backend-core.md)
- [API contracts](docs/architecture/api-contracts.md)
- [Product requirements](docs/product/prd.md)

## Module ownership

| Module | Responsibility |
| --- | --- |
| domain | Rules, roles, immutable values and errors |
| application | Use cases and dependency ports |
| infrastructure | PostgreSQL, migrations, security and source adapters |
| presentation | HTTP routes, validation and error mapping |
| api | Composition root, middleware and health |
| web | Status page and health proxy |

## Decisions

- [Modular monolith](docs/adr/0001-modular-monolith.md)
- [Foundation stack](docs/adr/0002-foundation-stack.md)
- [Health contract](docs/adr/0003-health-contract.md)
- [Module boundaries](docs/adr/0004-module-boundaries.md)
- [Identity and workspace security](docs/adr/0005-backend-security.md)
- [Durable run requests](docs/adr/0006-run-idempotency.md)

## Data Engineering

Airflow owns task orchestration. The Python ingestion adapter writes Bronze to MinIO and Silver to ClickHouse. dbt builds Gold models, and the backend exposes workspace-scoped analytics. See [Data Flow](docs/data-engineering/data-flow.md), [ADR 0007](docs/adr/0007-medallion-airflow.md) and [ADR 0008](docs/adr/0008-event-contract.md).
