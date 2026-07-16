"""Resume ingestion orchestration: validate → parse → clean → section-split."""

from dataclasses import dataclass
from uuid import uuid4

from app.backend.config import Settings, get_settings
from app.backend.services.cleaner import clean_text, detect_sections
from app.backend.services.parser import extract_text
from app.ml.nlp.sections import Section
from app.utils.exceptions import ParseError
from app.utils.validation import validate_pdf_upload


@dataclass(frozen=True)
class ParsedResume:
    document_id: str
    text: str
    sections: list[Section]


# In-memory store until PostgreSQL is wired in Phase 6; holds extracted text
# only (PDFs are never stored — privacy requirement, ARCHITECTURE.md §2.6).
_documents: dict[str, ParsedResume] = {}


def ingest_resume(
    filename: str, data: bytes, settings: Settings | None = None
) -> ParsedResume:
    """Validate and parse an uploaded resume PDF into clean sectioned text."""
    settings = settings or get_settings()
    validate_pdf_upload(filename, data, settings.max_upload_bytes)

    raw_text = extract_text(data, settings.parse_timeout_seconds)
    text = clean_text(raw_text)
    if not text:
        raise ParseError("PDF contains no extractable text")

    resume = ParsedResume(
        document_id=str(uuid4()),
        text=text,
        sections=detect_sections(text),
    )
    _documents[resume.document_id] = resume
    return resume


def get_document(document_id: str) -> ParsedResume | None:
    return _documents.get(document_id)
