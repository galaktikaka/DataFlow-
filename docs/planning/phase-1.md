# Phase 1 work plan

Milestone: System Design & Project Bootstrap. Each task has a reviewable branch and an issue draft below. The local branches are stacked in dependency order until their pull requests can be merged into develop.

| Issue | Branch | Goal | Acceptance |
| --- | --- | --- | --- |
| DF-001 Repository bootstrap | chore/DF-001-repository-bootstrap | Establish repository conventions and planning | Ignore rules, Git workflow, issue drafts and milestone documented |
| DF-002 System architecture | docs/DF-002-system-architecture | Define product boundaries and design | PRD, C4, ER, API contracts and ADRs cross-linked |
| DF-003 Development environment | chore/DF-003-development-environment | Reproducible local services | Compose Lite and Full profiles, Makefile, environment example and runbook |
| DF-004 Backend foundation | feature/DF-004-backend-foundation | Launch the API process | Liveness and readiness behavior tested with and without PostgreSQL |
| DF-005 Frontend foundation | feature/DF-005-frontend-foundation | Launch an accessible status page | Page reports API health and handles unavailable API, with automated tests |
| DF-006 CI pipeline | chore/DF-006-ci-pipeline | Validate the foundation | CI runs backend and frontend checks and validates Compose configuration |

## Issue bodies

### DF-001 Repository bootstrap
Business goal: make changes traceable and safe.
Dependencies: none. Tests: Git diff checks and repository file inspection.

### DF-002 System architecture
Business goal: agree on the product before implementation.
Dependencies: DF-001. Tests: review contracts and diagrams against the PRD.

### DF-003 Development environment
Business goal: let contributors reproduce the foundation locally.
Dependencies: DF-002. Tests: Compose configuration and clean startup when Docker is available.

### DF-004 Backend foundation
Business goal: provide a measurable API process and database readiness.
Dependencies: DF-003. Tests: HTTP health checks and readiness failure behavior.

### DF-005 Frontend foundation
Business goal: expose a simple service status page.
Dependencies: DF-004. Tests: frontend server and health proxy tests.

### DF-006 CI pipeline
Business goal: catch regressions before review.
Dependencies: DF-005. Tests: run the same checks locally and inspect workflow configuration.

## GitHub setup

Create the System Design & Project Bootstrap milestone and use each issue heading, goal and acceptance row above as its issue body. Assign issues to the milestone. Check existing issues and milestones before creating new ones. GitHub synchronization requires network access and repository permissions.
