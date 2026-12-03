"""SQLite schema introduced by migration 0002. Extend it with a new migration."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
)

metadata = MetaData()
JOB_ACTIVE = ("QUEUED", "ANALYZING", "EXTRACTING", "TRANSLATING", "VALIDATING")
EXPORT_ACTIVE = ("QUEUED", "RUNNING")
TERMINAL = ("COMPLETED", "FAILED")

documents = Table(
    "documents",
    metadata,
    Column("id", String, primary_key=True),
    Column("display_name", String, nullable=False),
    Column("page_count", Integer, nullable=False),
    Column("size_bytes", Integer, nullable=False),
    Column("created_at", String, nullable=False),
    Column("deleting_at", String),
)
pages = Table(
    "document_pages",
    metadata,
    Column("id", String, primary_key=True),
    Column(
        "document_id", ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    ),
    Column("page_number", Integer, nullable=False),
    Column("status", String, nullable=False),
    UniqueConstraint("document_id", "page_number"),
    CheckConstraint("status IN ('TEXT','BLANK','UNSUPPORTED')"),
)
blocks = Table(
    "document_blocks",
    metadata,
    Column("id", String, primary_key=True),
    Column(
        "page_id", ForeignKey("document_pages.id", ondelete="CASCADE"), nullable=False
    ),
    Column("position", Integer, nullable=False),
    Column("kind", String, nullable=False),
    Column("bbox", String),
    Column("source_text", Text, nullable=False),
    UniqueConstraint("page_id", "position"),
)
segments = Table(
    "translation_segments",
    metadata,
    Column("id", String, primary_key=True),
    Column(
        "block_id", ForeignKey("document_blocks.id", ondelete="CASCADE"), nullable=False
    ),
    Column("position", Integer, nullable=False),
    Column("status", String, nullable=False),
    Column("source_text", Text, nullable=False),
    Column("translated_text", Text),
    Column("failure_code", String),
    UniqueConstraint("block_id", "position"),
    CheckConstraint("status IN ('PENDING','TRANSLATED','PRESERVED','FAILED')"),
)
jobs = Table(
    "translation_jobs",
    metadata,
    Column("id", String, primary_key=True),
    Column(
        "document_id",
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    ),
    Column("status", String, nullable=False),
    Column("created_at", String, nullable=False),
    Column("updated_at", String, nullable=False),
    Column("revision", Integer, nullable=False, server_default="1"),
    Column("processed_pages", Integer, nullable=False, server_default="0"),
    Column("total_pages", Integer),
    Column("resolved_segments", Integer, nullable=False, server_default="0"),
    Column("total_segments", Integer),
    Column("failure_code", String),
    Column("failure_page", Integer),
    Column("failure_segment", String),
    Column("claim_token", String),
    Column("lease_until", Float),
    Column("model_id", String, nullable=False),
    Column("model_revision", String, nullable=False),
    CheckConstraint(
        "status IN ('QUEUED','ANALYZING','EXTRACTING','TRANSLATING',"
        "'VALIDATING','COMPLETED','FAILED')"
    ),
)
exports = Table(
    "export_files",
    metadata,
    Column("id", String, primary_key=True),
    Column(
        "job_id",
        ForeignKey("translation_jobs.id", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("format", String, nullable=False, server_default="reflow"),
    Column("notes_json", Text, nullable=False, server_default="[]"),
    Column("status", String, nullable=False),
    Column("created_at", String, nullable=False),
    Column("updated_at", String, nullable=False),
    Column("failure_code", String),
    Column("claim_token", String),
    Column("lease_until", Float),
    Column("artifact_key", String, unique=True),
    UniqueConstraint("job_id", "format", name="uq_export_files_job_format"),
    CheckConstraint(
        "status IN ('QUEUED','RUNNING','COMPLETED','FAILED')",
        name="ck_export_files_status",
    ),
    CheckConstraint(
        "format IN ('reflow','layout','bilingual')", name="ck_export_files_format"
    ),
)
Index("ix_documents_created", documents.c.created_at, documents.c.id)
Index("ix_jobs_claim", jobs.c.status, jobs.c.lease_until, jobs.c.created_at)
Index("ix_exports_claim", exports.c.status, exports.c.lease_until, exports.c.created_at)
