# Backend Core architecture

DataFlow is a modular monolith. HTTP adapters call use cases through injected repositories and security capabilities. Domain and application modules do not import FastAPI or SQLAlchemy.

| Boundary | Ownership |
| --- | --- |
| domain | Immutable values, roles, run transitions and application errors |
| application | Use cases, repository ports, connector contracts and authorization |
| infrastructure | Async SQLAlchemy repositories, Alembic schema, JWT, Argon2, Fernet and connector adapters |
| presentation | HTTP validation, routes, error mapping and request context |
| api | Composition root, middleware and health endpoints |

Each workspace mutation records an audit event in the same transaction. Repository queries include the workspace ID. Database constraints also prevent cross-workspace pipeline references. Authentication and profile operations are global to a user.

## Connector boundary

A registry resolves a kind to an adapter with async validation and preview operations. CSV reads are confined to the configured root. PostgreSQL connections use an operator-controlled host allowlist and read-only sessions. REST resolves and checks public addresses, pins the selected address for TLS, rejects redirects and bounds response size. These connectors provide validation and preview. They do not execute pipelines.

## Runtime boundaries

The web process accepts requests and stores configuration in PostgreSQL. No worker, scheduler or destination writer is deployed. Queued and cancelled are the only run states produced by this API. Public deployment needs TLS termination, rate limiting, secret management and operational monitoring.
