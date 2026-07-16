"""Resume ingestion orchestration: validate → inspect → parse → clean → split.

Extracted text lives only in a bounded in-memory store until PostgreSQL
arrives in Phase 6 (PDFs themselves are never stored — ARCHITECTURE.md §2.6).
Entries evict oldest-first past _MAX_STORED_DOCUMENTS and can be purged
explicitly, keeping retention finite per the privacy note.
"""

from collections import OrderedDict
from dataclasses import dataclass
from functools import partial
from uuid import uuid4

from app.backend.config import Settings, get_settings
from app.backend.services.cleaner import clean_text, detect_sections
from app.backend.services.parser import extract_text, run_with_timeout
from app.ml.nlp.sections import Section
from app.utils.exceptions import ParseError
from app.utils.validation import inspect_pdf_structure, validate_pdf_upload


@dataclass(frozen=True)
class ParsedResume:
    document_id: str
    text: str
    sections: list[Section]


_MAX_STORED_DOCUMENTS = 128
_documents: OrderedDict[str, ParsedResume] = OrderedDict()


def ingest_resume(
    filename: str, data: bytes, settings: Settings | None = None
) -> ParsedResume:
    """Validate and parse an uploaded resume PDF into clean sectioned text."""
    settings = settings or get_settings()
    validate_pdf_upload(filename, data, settings.max_upload_bytes)
    run_with_timeout(
        partial(inspect_pdf_structure, data, settings.max_pdf_pages),
        settings.parse_timeout_seconds,
        "PDF inspection",
    )

    raw_text = extract_text(data, settings.parse_timeout_seconds)
    text = clean_text(raw_text)
    if not text:
        raise ParseError("PDF contains no extractable text")

    resume = ParsedResume(
        document_id=str(uuid4()),
        text=text,
        sections=detect_sections(text),
    )
    _store_document(resume)
    return resume


def _store_document(resume: ParsedResume) -> None:
    _documents[resume.document_id] = resume
    while len(_documents) > _MAX_STORED_DOCUMENTS:
        _documents.popitem(last=False)


def get_document(document_id: str) -> ParsedResume | None:
    return _documents.get(document_id)


def purge_document(document_id: str) -> bool:
    """Remove one stored document; returns True if it existed."""
    return _documents.pop(document_id, None) is not None


def purge_all_documents() -> None:
    _documents.clear()
