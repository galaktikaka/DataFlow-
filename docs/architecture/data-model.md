# Backend data model

Alembic migrations define the physical schema. Workspace-scoped composite foreign keys prevent cross-workspace source and pipeline references.

```mermaid
erDiagram
  USERS ||--o{ MEMBERSHIPS : has
  WORKSPACES ||--o{ MEMBERSHIPS : grants
  USERS ||--o{ REFRESH_FAMILIES : owns
  REFRESH_FAMILIES ||--o{ REFRESH_TOKENS : contains
  WORKSPACES ||--o{ DATA_SOURCES : contains
  WORKSPACES ||--o{ PIPELINES : contains
  DATA_SOURCES ||--o{ PIPELINES : feeds
  PIPELINES ||--o{ PIPELINE_RUNS : requests
  USERS ||--o{ PIPELINE_RUNS : creates
  WORKSPACES ||--o{ AUDIT_LOGS : records
  USERS o|--o{ AUDIT_LOGS : acts
```

Memberships are unique per workspace and user. Source and pipeline names are unique within a workspace. Run keys are unique within a workspace. Refresh token identifiers are hashed and source credentials are encrypted. Audit entries carry an action, resource ID and optional request ID.
