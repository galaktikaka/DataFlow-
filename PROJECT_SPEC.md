# DataFlow product specification

See the [PRD](docs/product/prd.md) for product goals, users and scope.

Backend Core covers registration, login and refresh rotation, workspace membership, source validation and preview, pipeline definitions, idempotent queued run requests and audit history. The [API contracts](docs/architecture/api-contracts.md) describe the implemented routes.

Execution, scheduling, destination writes and recovery require a future worker milestone. A queued run does not mean data has been transferred.
