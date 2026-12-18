# ADR 0004 — Module boundaries

- Status: Accepted

## Context

DataFlow needs clear boundaries while its product behavior grows.

## Decision

Use a modular monolith with presentation, application, domain and infrastructure boundaries. Presentation handles HTTP. Application coordinates use cases through ports. Domain owns rules and values. Infrastructure implements database and external adapters. A worker can reuse application and domain code when execution is introduced.

## Consequences

Dependencies point toward the domain. Add modules when they have real behavior. Keep the Phase 1 readiness adapter small and avoid placeholder business modules.
