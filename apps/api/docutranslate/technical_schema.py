"""Additive SQLite schema for technical translation and review."""

from sqlalchemy import Column, ForeignKey, Index, Integer, String, Table, Text

from docutranslate.schema import metadata

glossaries = Table(
    "glossaries",
    metadata,
    Column("id", String, primary_key=True),
    Column("name", String, nullable=False),
    Column("domain", String, nullable=False),
    Column("version", Integer, nullable=False),
)
terms = Table(
    "glossary_terms",
    metadata,
    Column(
        "glossary_id", ForeignKey("glossaries.id", ondelete="CASCADE"), primary_key=True
    ),
    Column("key", String, primary_key=True),
    Column("source", String, nullable=False),
    Column("target", String, nullable=False),
    Column("mode", String, nullable=False),
    Column("verified", Integer, nullable=False),
)
profiles = Table(
    "translation_profiles",
    metadata,
    Column(
        "job_id",
        ForeignKey("translation_jobs.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("domain", String),
    Column("glossary_id", String),
    Column("glossary_version", Integer, nullable=False),
    Column("terms_json", Text, nullable=False),
    Column("context_key", String),
)
reviews = Table(
    "segment_reviews",
    metadata,
    Column(
        "segment_id",
        ForeignKey("translation_segments.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("revision", Integer, nullable=False),
    Column("origin", String, nullable=False),
    Column("issues_json", Text, nullable=False),
)
memory = Table(
    "translation_memory",
    metadata,
    Column("id", String, primary_key=True),
    Column("document_id", ForeignKey("documents.id", ondelete="CASCADE"), index=True),
    Column(
        "segment_id",
        ForeignKey("translation_segments.id", ondelete="CASCADE"),
        unique=True,
    ),
    Column("source", Text, nullable=False),
    Column("target", Text, nullable=False),
    Column("source_language", String, nullable=False),
    Column("target_language", String, nullable=False),
    Column("domain", String, nullable=False),
    Column("context_key", String, nullable=False),
    Column("model_revision", String, nullable=False),
    Column("glossary_version", Integer, nullable=False),
    Column("kind", String, nullable=False),
    Column("verified", Integer, nullable=False),
    Column("updated_at", String, nullable=False),
)
Index(
    "ix_memory_context",
    memory.c.context_key,
    memory.c.kind,
    memory.c.source,
    memory.c.verified,
    memory.c.updated_at,
)
Index(
    "ix_memory_domain",
    memory.c.domain,
    memory.c.source_language,
    memory.c.target_language,
    memory.c.updated_at,
)

P3_TABLES = (glossaries, terms, profiles, reviews, memory)
