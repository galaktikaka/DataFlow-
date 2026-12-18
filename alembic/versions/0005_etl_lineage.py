"""Track the raw objects and quality counts associated with a run."""

from alembic import op

revision = "0005_etl_lineage"
down_revision = "0004_etl_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """CREATE TABLE etl_batches (
            run_id uuid NOT NULL REFERENCES pipeline_runs(id) ON DELETE CASCADE,
            bronze_key text NOT NULL,
            accepted integer NOT NULL CHECK (accepted >= 0),
            rejected integer NOT NULL CHECK (rejected >= 0),
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (run_id, bronze_key)
        )"""
    )


def downgrade() -> None:
    op.drop_table("etl_batches")
