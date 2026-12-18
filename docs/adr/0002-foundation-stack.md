# ADR 0002 — Foundation stack

- Status: Accepted

## Context

The project needs a small local environment that can run on Apple Silicon and in Linux CI.

## Decision

Use Python 3.12 with FastAPI for the API, PostgreSQL 17 for metadata and Node.js 24 for a dependency-free status page. Use Docker Compose profiles for Lite and Full. Keep the application modular and introduce a worker when execution is implemented.

## Consequences

The Lite profile needs no database. Full mode exercises a real PostgreSQL connection. Browser code uses native modules and Node's built-in test runner. A larger UI may warrant TypeScript and a dedicated build tool.

The official image tag families include ARM64 variants. Local image pulls and container startup still require a running Docker daemon.
