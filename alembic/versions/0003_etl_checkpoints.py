"""Add incremental ETL checkpoint storage."""

from alembic import op

revision = "0003_etl_checkpoints"
down_revision = "0002_pipeline_source"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """CREATE TABLE etl_checkpoints (
            workspace_id uuid NOT NULL,
            pipeline_id uuid NOT NULL,
            cursor jsonb NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY(workspace_id,pipeline_id),
            FOREIGN KEY(workspace_id,pipeline_id)
                REFERENCES pipelines(workspace_id,id) ON DELETE CASCADE
        )"""
    )


def downgrade() -> None:
    op.drop_table("etl_checkpoints")
