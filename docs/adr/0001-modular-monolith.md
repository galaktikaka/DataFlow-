# ADR 0001: Start with a modular monolith

- Status: Accepted
- Date: 2026-12-12

## Context

DataFlow is an early portfolio project. Its product requirements are not yet detailed enough to justify independently deployed services, and operating a distributed system would add overhead before the domain boundaries are known.

## Decision

Start with one Python modular monolith. Keep HTTP, application behavior, domain concepts, and infrastructure adapters in explicit modules. Run long-running data work in a separate worker process only when the MVP requires it.

## Consequences

- Local development and deployment stay simple.
- Modules can be tested independently and boundaries can evolve with evidence.
- A later split into services requires a concrete operational or scaling need and a new ADR.
