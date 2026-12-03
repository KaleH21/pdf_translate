"""Persist native PDF documents, translation checkpoints, and exports."""

from alembic import op

from docutranslate.schema import metadata

revision = "0002_pdf_mvp"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    metadata.create_all(op.get_bind(), checkfirst=False)


def downgrade() -> None:
    metadata.drop_all(op.get_bind(), checkfirst=False)
