"""Create the Backend Core schema."""

from alembic import op

revision = "0001_backend_core"
down_revision = None
branch_labels = None
depends_on = None

# Frozen SQL keeps historical migrations independent of the current application schema.
TABLES = (
    """CREATE TABLE users (
        id uuid PRIMARY KEY, email varchar(320) NOT NULL UNIQUE,
        display_name varchar(120) NOT NULL, password_hash text NOT NULL,
        is_active boolean NOT NULL DEFAULT true, created_at timestamptz NOT NULL DEFAULT now()
    )""",
    """CREATE TABLE workspaces (
        id uuid PRIMARY KEY, name varchar(120) NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now()
    )""",
    """CREATE TABLE memberships (
        id uuid PRIMARY KEY, workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
        user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE, role varchar(16) NOT NULL,
        UNIQUE (workspace_id, user_id), CHECK (role IN ('owner','admin','editor','viewer'))
    )""",
    """CREATE TABLE refresh_families (
        id uuid PRIMARY KEY, user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        revoked_at timestamptz, created_at timestamptz NOT NULL DEFAULT now()
    )""",
    """CREATE TABLE refresh_tokens (
        id uuid PRIMARY KEY, family_id uuid NOT NULL REFERENCES refresh_families(id)
            ON DELETE CASCADE,
        token_hash varchar(64) NOT NULL UNIQUE, expires_at timestamptz NOT NULL,
        consumed_at timestamptz, created_at timestamptz NOT NULL DEFAULT now()
    )""",
    """CREATE TABLE data_sources (
        id uuid PRIMARY KEY, workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
        name varchar(120) NOT NULL, kind varchar(32) NOT NULL, config jsonb NOT NULL,
        encrypted_credentials text, created_at timestamptz NOT NULL DEFAULT now(),
        UNIQUE (workspace_id, name)
    )""",
    """CREATE TABLE pipelines (
        id uuid PRIMARY KEY, workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
        name varchar(120) NOT NULL, config jsonb NOT NULL, version integer NOT NULL DEFAULT 1,
        created_at timestamptz NOT NULL DEFAULT now(), UNIQUE (workspace_id, name),
        UNIQUE (workspace_id, id)
    )""",
    """CREATE TABLE pipeline_runs (
        id uuid PRIMARY KEY, workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
        pipeline_id uuid NOT NULL, created_by uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
        idempotency_key varchar(128) NOT NULL, status varchar(16) NOT NULL DEFAULT 'queued',
        finished_at timestamptz, created_at timestamptz NOT NULL DEFAULT now(),
        FOREIGN KEY (workspace_id, pipeline_id) REFERENCES pipelines(workspace_id, id),
        UNIQUE (workspace_id, idempotency_key),
        CHECK (status IN ('queued','running','succeeded','failed','cancelled'))
    )""",
    """CREATE TABLE audit_logs (
        id uuid PRIMARY KEY, workspace_id uuid NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
        actor_id uuid REFERENCES users(id) ON DELETE SET NULL, action varchar(100) NOT NULL,
        resource_id uuid NOT NULL, request_id varchar(64),
        created_at timestamptz NOT NULL DEFAULT now()
    )""",
)


def upgrade() -> None:
    for statement in TABLES:
        op.execute(statement)
    for table in ("memberships", "data_sources", "pipelines", "pipeline_runs", "audit_logs"):
        op.create_index(f"ix_{table}_workspace", table, ["workspace_id"])
    op.create_index("ix_refresh_tokens_family", "refresh_tokens", ["family_id"])


def downgrade() -> None:
    for table in (
        "audit_logs",
        "pipeline_runs",
        "pipelines",
        "data_sources",
        "refresh_tokens",
        "refresh_families",
        "memberships",
        "workspaces",
        "users",
    ):
        op.drop_table(table)
