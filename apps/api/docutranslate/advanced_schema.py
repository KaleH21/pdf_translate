from sqlalchemy import Column, ForeignKey, String, Table, Text

from docutranslate.schema import metadata

page_details = Table(
    "page_details",
    metadata,
    Column(
        "page_id", ForeignKey("document_pages.id", ondelete="CASCADE"), primary_key=True
    ),
    Column("method", String, nullable=False),
    Column("layout_json", Text, nullable=False),
)
