"""Unit tests for the resume ingestion service and its in-memory store."""

import pytest

from app.backend.services import resume_service
from app.utils.exceptions import ParseError
from tests.pdf_fixtures import build_sample_resume_pdf


def test_ingest_stores_document_for_later_lookup() -> None:
    parsed = resume_service.ingest_resume("resume.pdf", build_sample_resume_pdf())
    assert resume_service.get_document(parsed.document_id) is parsed


def test_get_document_returns_none_for_unknown_id() -> None:
    assert resume_service.get_document("nope") is None


def test_purge_document_removes_entry() -> None:
    parsed = resume_service.ingest_resume("resume.pdf", build_sample_resume_pdf())
    assert resume_service.purge_document(parsed.document_id) is True
    assert resume_service.get_document(parsed.document_id) is None
    assert resume_service.purge_document(parsed.document_id) is False


def test_store_evicts_oldest_beyond_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(resume_service, "_MAX_STORED_DOCUMENTS", 2)
    pdf = build_sample_resume_pdf()
    first = resume_service.ingest_resume("resume.pdf", pdf)
    second = resume_service.ingest_resume("resume.pdf", pdf)
    third = resume_service.ingest_resume("resume.pdf", pdf)

    assert resume_service.get_document(first.document_id) is None
    assert resume_service.get_document(second.document_id) is second
    assert resume_service.get_document(third.document_id) is third


def test_text_that_cleans_to_nothing_raises_parse_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        resume_service, "extract_text", lambda data, timeout: "\x01\x02\x03"
    )
    with pytest.raises(ParseError, match="no extractable text"):
        resume_service.ingest_resume("resume.pdf", build_sample_resume_pdf())
