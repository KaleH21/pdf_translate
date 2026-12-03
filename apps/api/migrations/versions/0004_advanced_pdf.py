"""Persist page extraction details and allow several export formats per job."""

import sqlalchemy as sa
from alembic import op

from docutranslate.advanced_schema import page_details

revision = "0004_advanced_pdf"
down_revision = "0003_technical_translation"
branch_labels = None
depends_on = None

CONVENTION = {
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_status",
}


def upgrade() -> None:
    page_details.create(op.get_bind())
    with op.batch_alter_table("export_files", naming_convention=CONVENTION) as batch:
        batch.drop_constraint("uq_export_files_job_id", type_="unique")
        batch.add_column(
            sa.Column("format", sa.String(), nullable=False, server_default="reflow")
        )
        batch.add_column(
            sa.Column("notes_json", sa.Text(), nullable=False, server_default="[]")
        )
        batch.create_unique_constraint(
            "uq_export_files_job_format", ["job_id", "format"]
        )
        batch.create_check_constraint(
            "ck_export_files_format", "format IN ('reflow','layout','bilingual')"
        )


def downgrade() -> None:
    # The legacy schema can retain only the original reflow record for each job.
    op.execute(sa.text("DELETE FROM export_files WHERE format != 'reflow'"))
    with op.batch_alter_table("export_files", naming_convention=CONVENTION) as batch:
        batch.drop_constraint("uq_export_files_job_format", type_="unique")
        batch.drop_constraint("ck_export_files_format", type_="check")
        batch.drop_column("notes_json")
        batch.drop_column("format")
        batch.create_unique_constraint("uq_export_files_job_id", ["job_id"])
    page_details.drop(op.get_bind())
