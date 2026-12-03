"""Persist glossary versions, job profiles, review metadata, and translation memory."""

from alembic import op

from docutranslate.schema import metadata
from docutranslate.technical_schema import P3_TABLES

revision = "0003_technical_translation"
down_revision = "0002_pdf_mvp"
branch_labels = None
depends_on = None


def upgrade() -> None:
    metadata.create_all(op.get_bind(), tables=P3_TABLES, checkfirst=False)


def downgrade() -> None:
    metadata.drop_all(op.get_bind(), tables=P3_TABLES, checkfirst=False)
