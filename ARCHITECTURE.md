# System architecture

DataFlow starts as a modular monolith. The HTTP adapter calls application use cases, which depend on domain rules and ports. Infrastructure implements external adapters. A worker is planned for ingestion execution.

## Design documents

- [C4 context, container and component views](docs/architecture/c4.md)
- [Logical ER model](docs/architecture/data-model.md)
- [API contracts](docs/architecture/api-contracts.md)
- [Product requirements](docs/product/prd.md)

## Module ownership

| Module | Responsibility |
| --- | --- |
| presentation | HTTP routes, validation and response mapping |
| application | Use cases and interfaces for external dependencies |
| domain | Framework independent rules and values |
| infrastructure | PostgreSQL, configuration and external adapters |
| web | Status page and same-origin health proxy |

Phase 1 implements only the process and database health adapter and the status page. Product modules and database tables are added with their use cases.

## Decisions

- [Modular monolith](docs/adr/0001-modular-monolith.md)
- [Foundation stack](docs/adr/0002-foundation-stack.md)
- [Health contract](docs/adr/0003-health-contract.md)
- [Module boundaries](docs/adr/0004-module-boundaries.md)
