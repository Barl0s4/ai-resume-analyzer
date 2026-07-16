"""Unit tests for the PDF parsing service."""

import time

import pytest

from app.backend.services import parser
from app.utils.exceptions import EncryptedPDFError, ParseError
from tests.pdf_fixtures import (
    build_blank_pdf,
    build_corrupt_pdf,
    build_empty_password_encrypted_pdf,
    build_pdf,
    build_sample_resume_pdf,
)

TIMEOUT = 10.0


def test_extracts_text_from_valid_pdf() -> None:
    text = parser.extract_text(build_sample_resume_pdf(), TIMEOUT)
    assert "Jane Doe" in text
    assert "FastAPI" in text


def test_extracts_all_pages() -> None:
    data = build_pdf(["Page one text", "Page two text"])
    text = parser.extract_text(data, TIMEOUT)
    assert "Page one text" in text
    assert "Page two text" in text


def test_fifty_page_pdf_extracts_every_page() -> None:
    data = build_pdf([f"Content of page {n}" for n in range(1, 51)])
    text = parser.extract_text(data, TIMEOUT)
    assert "Content of page 1" in text
    assert "Content of page 25" in text
    assert "Content of page 50" in text


def test_corrupt_pdf_raises_parse_error() -> None:
    with pytest.raises(ParseError):
        parser.extract_text(build_corrupt_pdf(), TIMEOUT)


def test_pdf_without_text_raises_parse_error() -> None:
    with pytest.raises(ParseError, match="no extractable text"):
        parser.extract_text(build_blank_pdf(), TIMEOUT)


def test_falls_back_to_pdfplumber_when_pypdf_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(data: bytes) -> str:
        raise RuntimeError("pypdf exploded")

    monkeypatch.setattr(parser, "_extract_with_pypdf", broken)
    text = parser.extract_text(build_sample_resume_pdf(), TIMEOUT)
    assert "Jane Doe" in text


def test_fallback_path_still_rejects_empty_password_encryption(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """pdfminer silently decrypts empty-password PDFs; the fallback must not."""

    def broken(data: bytes) -> str:
        raise RuntimeError("pypdf exploded")

    monkeypatch.setattr(parser, "_extract_with_pypdf", broken)
    with pytest.raises(EncryptedPDFError):
        parser.extract_text(build_empty_password_encrypted_pdf(), TIMEOUT)


def test_slow_parse_raises_timeout_parse_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def slow(data: bytes) -> str:
        time.sleep(1.0)
        return "too late"

    monkeypatch.setattr(parser, "_extract", slow)
    with pytest.raises(ParseError, match="timed out"):
        parser.extract_text(b"%PDF-", 0.05)
