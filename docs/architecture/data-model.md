# Planned data model

This is the logical model for the product MVP. Phase 1 does not create application tables or migrations. Review constraints and migrations when implementing each module.

```mermaid
erDiagram
  USER ||--o{ MEMBERSHIP : has
  WORKSPACE ||--o{ MEMBERSHIP : grants
  USER ||--o{ REFRESH_SESSION : owns
  WORKSPACE ||--o{ DATA_SOURCE : contains
  WORKSPACE ||--o{ PIPELINE : contains
  PIPELINE ||--o{ PIPELINE_RUN : requests
  USER ||--o{ PIPELINE_RUN : creates
  WORKSPACE ||--o{ AUDIT_LOG : records
  USER ||--o{ AUDIT_LOG : acts
  USER {
    uuid id PK
    string email UK
    string password_hash
  }
  WORKSPACE {
    uuid id PK
    string name
    string slug UK
  }
  MEMBERSHIP {
    uuid id PK
    uuid workspace_id FK
    uuid user_id FK
    string role
  }
  REFRESH_SESSION {
    uuid id PK
    uuid user_id FK
    string token_hash
    timestamp expires_at
    timestamp consumed_at
  }
  DATA_SOURCE {
    uuid id PK
    uuid workspace_id FK
    string kind
    json config
    string encrypted_credentials
  }
  PIPELINE {
    uuid id PK
    uuid workspace_id FK
    string name
    int version
    json config
  }
  PIPELINE_RUN {
    uuid id PK
    uuid pipeline_id FK
    uuid workspace_id FK
    uuid created_by FK
    string idempotency_key
    string status
  }
  AUDIT_LOG {
    uuid id PK
    uuid workspace_id FK
    uuid actor_id FK
    string action
    timestamp created_at
  }
```

Enforce unique membership per workspace and user, unique resource names within a workspace, and unique run keys within a workspace. Verify that a run's pipeline belongs to the same workspace. Store password hashes and encrypted connector credentials. Retain audit records according to an explicit policy before enabling deletion.
