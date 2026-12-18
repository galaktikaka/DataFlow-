# Roadmap

| Milestone | Scope | Acceptance |
| --- | --- | --- |
| Phase 1 | System Design & Project Bootstrap | DF-001 through DF-006, clean startup and CI |
| Phase 2 | Backend Core | Identity, workspace isolation, sources, definitions, queued runs and audit, verified against PostgreSQL |
| Phase 3 | Data Engineering | Airflow ingestion, Medallion layers, dbt marts, API analytics | Disposable service and end-to-end checks pass |
| Phase 4 | Dashboard | Pipeline and run visibility |
| Phase 5 | Reliability | Metrics, failure tests and runbooks |
| Release | Portfolio release | Verified end-to-end example and documented limitations |

Phase 2 is implemented locally and awaits full verification. Each phase requires its acceptance checks before the next begins.

Phase 3 has local implementation on stacked task branches. Live infrastructure and CI acceptance are pending. Phase 4 has not started.
