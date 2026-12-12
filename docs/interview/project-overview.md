# Interview notes: DataFlow

## Current truthful summary

DataFlow is an early-stage portfolio project for reliable data ingestion. The current foundation is a typed FastAPI service with a health route, reproducible Python tooling, and a documented modular-monolith direction. The pipeline and connector behavior remains planned and should not be presented as implemented.

## Topics to explain as the project grows

- Why a modular monolith is the current starting point.
- How pipeline run state, idempotency, and retries are designed once requirements are settled.
- How synthetic data and local infrastructure keep examples reproducible.
