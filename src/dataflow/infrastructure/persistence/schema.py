"""SQLAlchemy Core schema. Alembic owns schema changes."""

from datetime import datetime
from uuid import UUID as UUIDValue

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

metadata = sa.MetaData()


def identifier() -> sa.Column[UUIDValue]:
    return sa.Column("id", UUID(as_uuid=True), primary_key=True)


def created() -> sa.Column[datetime]:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    )


def reference(name: str, target: str, ondelete: str = "CASCADE") -> sa.Column[UUIDValue]:
    return sa.Column(
        name, UUID(as_uuid=True), sa.ForeignKey(target, ondelete=ondelete), nullable=False
    )


users = sa.Table(
    "users",
    metadata,
    identifier(),
    sa.Column("email", sa.String(320), nullable=False, unique=True),
    sa.Column("display_name", sa.String(120), nullable=False),
    sa.Column("password_hash", sa.Text, nullable=False),
    sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
    created(),
)
workspaces = sa.Table(
    "workspaces",
    metadata,
    identifier(),
    sa.Column("name", sa.String(120), nullable=False),
    created(),
)
memberships = sa.Table(
    "memberships",
    metadata,
    identifier(),
    reference("workspace_id", "workspaces.id"),
    reference("user_id", "users.id"),
    sa.Column("role", sa.String(16), nullable=False),
    sa.UniqueConstraint("workspace_id", "user_id"),
    sa.CheckConstraint("role IN ('owner','admin','editor','viewer')"),
)
refresh_families = sa.Table(
    "refresh_families",
    metadata,
    identifier(),
    reference("user_id", "users.id"),
    sa.Column("revoked_at", sa.DateTime(timezone=True)),
    created(),
)
refresh_tokens = sa.Table(
    "refresh_tokens",
    metadata,
    identifier(),
    reference("family_id", "refresh_families.id"),
    sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
    sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("consumed_at", sa.DateTime(timezone=True)),
    created(),
)
sources = sa.Table(
    "data_sources",
    metadata,
    identifier(),
    reference("workspace_id", "workspaces.id"),
    sa.Column("name", sa.String(120), nullable=False),
    sa.Column("kind", sa.String(32), nullable=False),
    sa.Column("config", JSONB, nullable=False),
    sa.Column("encrypted_credentials", sa.Text),
    created(),
    sa.UniqueConstraint("workspace_id", "name"),
    sa.UniqueConstraint("workspace_id", "id", name="uq_source_workspace_id"),
)
pipelines = sa.Table(
    "pipelines",
    metadata,
    identifier(),
    reference("workspace_id", "workspaces.id"),
    sa.Column("name", sa.String(120), nullable=False),
    sa.Column("config", JSONB, nullable=False),
    sa.Column("source_id", UUID(as_uuid=True), nullable=False),
    sa.ForeignKeyConstraint(
        ["workspace_id", "source_id"],
        ["data_sources.workspace_id", "data_sources.id"],
        name="fk_pipeline_source_workspace",
    ),
    sa.Column("version", sa.Integer, nullable=False, server_default="1"),
    created(),
    sa.UniqueConstraint("workspace_id", "name"),
    sa.UniqueConstraint("workspace_id", "id"),
)
runs = sa.Table(
    "pipeline_runs",
    metadata,
    identifier(),
    reference("workspace_id", "workspaces.id"),
    sa.Column("pipeline_id", UUID(as_uuid=True), nullable=False),
    reference("created_by", "users.id", "RESTRICT"),
    sa.Column("idempotency_key", sa.String(128), nullable=False),
    sa.Column("status", sa.String(16), nullable=False, server_default="queued"),
    sa.Column("finished_at", sa.DateTime(timezone=True)),
    created(),
    sa.ForeignKeyConstraint(
        ["workspace_id", "pipeline_id"], ["pipelines.workspace_id", "pipelines.id"]
    ),
    sa.UniqueConstraint("workspace_id", "idempotency_key"),
    sa.CheckConstraint("status IN ('queued','running','succeeded','failed','cancelled')"),
)
audit_logs = sa.Table(
    "audit_logs",
    metadata,
    identifier(),
    reference("workspace_id", "workspaces.id"),
    sa.Column("actor_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
    sa.Column("action", sa.String(100), nullable=False),
    sa.Column("resource_id", UUID(as_uuid=True), nullable=False),
    sa.Column("request_id", sa.String(64)),
    created(),
)
for table in (memberships, sources, pipelines, runs, audit_logs):
    sa.Index(f"ix_{table.name}_workspace", table.c.workspace_id)
sa.Index("ix_refresh_tokens_family", refresh_tokens.c.family_id)


etl_checkpoints = sa.Table(
    "etl_checkpoints",
    metadata,
    reference("workspace_id", "workspaces.id"),
    sa.Column("pipeline_id", UUID(as_uuid=True), nullable=False),
    sa.Column("cursor", JSONB, nullable=False),
    sa.Column(
        "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    ),
    sa.PrimaryKeyConstraint("workspace_id", "pipeline_id"),
    sa.ForeignKeyConstraint(
        ["workspace_id", "pipeline_id"],
        ["pipelines.workspace_id", "pipelines.id"],
        ondelete="CASCADE",
    ),
)


etl_requests = sa.Table(
    "etl_requests",
    metadata,
    sa.Column(
        "run_id",
        UUID(as_uuid=True),
        sa.ForeignKey("pipeline_runs.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    sa.Column("mode", sa.String(16), nullable=False),
    sa.Column("options", JSONB, nullable=False),
    created(),
    sa.CheckConstraint("mode IN ('full','incremental','backfill','stream')"),
)


etl_batches = sa.Table(
    "etl_batches",
    metadata,
    sa.Column("run_id", UUID(as_uuid=True), sa.ForeignKey("pipeline_runs.id", ondelete="CASCADE")),
    sa.Column("bronze_key", sa.Text, nullable=False),
    sa.Column("accepted", sa.Integer, nullable=False),
    sa.Column("rejected", sa.Integer, nullable=False),
    created(),
    sa.PrimaryKeyConstraint("run_id", "bronze_key"),
    sa.CheckConstraint("accepted >= 0"),
    sa.CheckConstraint("rejected >= 0"),
)
