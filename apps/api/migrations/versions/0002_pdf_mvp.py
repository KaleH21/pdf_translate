"""Persist native PDF documents, translation checkpoints, and exports."""

import sqlalchemy as sa
from alembic import op

from docutranslate.schema import (
    blocks,
    documents,
    jobs,
    metadata,
    pages,
    segments,
)

revision = "0002_pdf_mvp"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None
TABLES = (documents, pages, blocks, segments, jobs)


def upgrade() -> None:
    metadata.create_all(op.get_bind(), tables=TABLES, checkfirst=False)
    op.create_table(
        "export_files",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "job_id",
            sa.String(),
            sa.ForeignKey("translation_jobs.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.Column("failure_code", sa.String()),
        sa.Column("claim_token", sa.String()),
        sa.Column("lease_until", sa.Float()),
        sa.Column("artifact_key", sa.String(), unique=True),
        sa.CheckConstraint("status IN ('QUEUED','RUNNING','COMPLETED','FAILED')"),
    )
    op.create_index(
        "ix_exports_claim", "export_files", ["status", "lease_until", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("export_files")
    metadata.drop_all(op.get_bind(), tables=TABLES, checkfirst=False)
