"""Persist immutable Airflow dispatch parameters for a run."""

from alembic import op

revision = "0004_etl_requests"
down_revision = "0003_etl_checkpoints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """CREATE TABLE etl_requests (
            run_id uuid PRIMARY KEY REFERENCES pipeline_runs(id) ON DELETE CASCADE,
            mode varchar(16) NOT NULL CHECK (mode IN ('full','incremental','backfill','stream')),
            options jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )"""
    )


def downgrade() -> None:
    op.drop_table("etl_requests")
