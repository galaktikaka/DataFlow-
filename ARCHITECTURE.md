# Architecture

## Current foundation

The repository starts as a Python modular monolith. FastAPI is the HTTP adapter; the initial health route is intentionally small and does not depend on a database. Product behavior and connector boundaries will be added when the MVP requirements are agreed.

```text
HTTP client -> FastAPI API -> (future application use cases) -> (future adapters)
                                                       PostgreSQL / worker / sources
```

## Boundaries

- `dataflow.api`: HTTP routing and API composition.
- Future application modules: use cases and orchestration, independent of HTTP.
- Future domain modules: pipeline and run concepts, without framework imports.
- Future infrastructure adapters: persistence, source connectors, and job execution.

The future modules are architectural boundaries, not empty directories; create them alongside real functionality.

## Runtime shape

The first version uses one API process. Data processing is expected to run in a separate worker process if confirmed by the product design. PostgreSQL, a queue, and a web dashboard are not part of this foundation commit.

## Decision records

- [ADR 0001: Start with a modular monolith](docs/adr/0001-modular-monolith.md)
