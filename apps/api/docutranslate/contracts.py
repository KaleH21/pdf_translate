from typing import Literal

from pydantic import BaseModel, Field

from docutranslate.translation.terminology import Domain


class ModelStatus(BaseModel):
    status: Literal["READY", "MISSING", "INCOMPATIBLE"]
    reason: str | None = None


class Failure(BaseModel):
    code: str
    message: str
    page_number: int | None = None
    segment_id: str | None = None


class Job(BaseModel):
    id: str
    document_id: str
    status: str
    revision: int
    updated_at: str
    processed_pages: int
    total_pages: int | None
    resolved_segments: int
    total_segments: int | None
    failure: Failure | None = None


ExportFormat = Literal["reflow", "layout", "bilingual"]


class ExportNote(BaseModel):
    page_number: int
    code: str


class Export(BaseModel):
    id: str
    document_id: str
    status: str
    failure: Failure | None = None
    format: ExportFormat = "reflow"
    notes: list[ExportNote] = Field(default_factory=list)


class Document(BaseModel):
    id: str
    display_name: str
    page_count: int
    created_at: str
    job_id: str | None = None
    job_status: str | None = None
    export_id: str | None = None


class Page(BaseModel):
    id: str
    page_number: int
    status: str
    method: Literal["NATIVE", "OCR", "MIXED", "BLANK", "UNSUPPORTED"] | None = None
    confidence: float | None = None
    warnings: list[str] = Field(default_factory=list)
    columns: int | None = None
    tables: int = 0


class Segment(BaseModel):
    id: str
    block_id: str
    kind: str
    status: str
    source_text: str
    translated_text: str | None
    failure: Failure | None = None
    revision: int = 0
    origin: str | None = None
    issues: list[str] = Field(default_factory=list)


class StartJob(BaseModel):
    document_id: str = Field(min_length=1, max_length=64)
    domain: Domain | None = None
    glossary_id: str | None = Field(default=None, max_length=64)


class Listing[T: (Document, Page, Segment)](BaseModel):
    items: list[T]
    next_cursor: str | None = None


MESSAGES = {
    "INVALID_PDF": "The PDF could not be read.",
    "UNSUPPORTED_MEDIA_TYPE": "Choose a PDF file.",
    "PDF_ENCRYPTED": "The PDF is password protected or encrypted.",
    "UPLOAD_TOO_LARGE": "The upload exceeds the configured limit.",
    "ORIGIN_NOT_ALLOWED": "This browser origin is not allowed.",
    "NOT_FOUND": "The requested resource is unavailable.",
    "MODEL_NOT_READY": "Prepare and verify the local translation model.",
    "DOCUMENT_BUSY": "Wait for local processing to finish before deleting.",
    "TRANSLATION_INCOMPLETE": "Complete the translation before exporting.",
    "EXPORT_NOT_READY": "The PDF is still unavailable.",
    "INVALID_REQUEST": "Check the request fields.",
    "STORAGE_UNAVAILABLE": "Local storage is temporarily unavailable. Try again.",
    "PROCESSING_LIMIT_EXCEEDED": "The PDF exceeds a configured processing limit.",
    "NO_TRANSLATABLE_TEXT": "No translatable page text was found.",
    "UNSUPPORTED_PAGE": "The page has content that could not be extracted reliably.",
    "EXTRACTION_FAILED": "The page could not be extracted.",
    "TRANSLATION_FAILED": "The local model could not translate this segment.",
    "PROTECTED_CONTENT_MISMATCH": "Technical content changed during translation.",
    "EXPORT_FAILED": "PDF generation failed. Check the local font and storage.",
    "EXPORT_STALE": "The translation changed. Generate a new PDF.",
    "INVALID_TRANSFER": "Check the import format, fields, and record limit.",
    "REQUEST_TOO_LARGE": "The request exceeds the configured limit.",
    "EDIT_CONFLICT": "Another edit was saved. Reload this segment before editing.",
    "SEGMENT_NOT_EDITABLE": "This segment has no editable translation.",
}


class Problem(Exception):
    def __init__(self, status: int, code: str, **details: int | str):
        super().__init__(code)
        self.status = status
        self.code = code
        self.details = details

    def envelope(self) -> dict:
        error = {"code": self.code, "message": MESSAGES[self.code]}
        if self.details:
            error["details"] = self.details
        return {"error": error}


def failure(code: str, page: int | None = None, segment: str | None = None) -> Failure:
    return Failure(
        code=code, message=MESSAGES[code], page_number=page, segment_id=segment
    )
