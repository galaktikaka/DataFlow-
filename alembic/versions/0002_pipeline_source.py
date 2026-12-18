"""Enforce workspace-scoped pipeline source references."""

from alembic import op

revision = "0002_pipeline_source"
down_revision = "0001_backend_core"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE data_sources ADD CONSTRAINT uq_source_workspace_id UNIQUE (workspace_id, id)"
    )
    op.execute("ALTER TABLE pipelines ADD COLUMN source_id uuid")
    # Existing rows must contain a valid workspace-local source_id in their config.
    op.execute("UPDATE pipelines SET source_id = (config->>'source_id')::uuid")
    op.execute("ALTER TABLE pipelines ALTER COLUMN source_id SET NOT NULL")
    op.execute(
        "ALTER TABLE pipelines ADD CONSTRAINT fk_pipeline_source_workspace "
        "FOREIGN KEY (workspace_id, source_id) REFERENCES data_sources (workspace_id, id)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE pipelines DROP CONSTRAINT fk_pipeline_source_workspace")
    op.execute("ALTER TABLE pipelines DROP COLUMN source_id")
    op.execute("ALTER TABLE data_sources DROP CONSTRAINT uq_source_workspace_id")
