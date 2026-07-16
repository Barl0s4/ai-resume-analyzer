"""Unit tests for upload validation and PDF structure inspection."""

import pytest

from app.utils.exceptions import (
    EncryptedPDFError,
    FileTooLargeError,
    JavaScriptPDFError,
    PageLimitExceededError,
    UnsupportedFileTypeError,
    ValidationError,
)
from app.utils.validation import inspect_pdf_structure, validate_pdf_upload
from tests.pdf_fixtures import (
    build_corrupt_pdf,
    build_encrypted_pdf,
    build_js_pdf,
    build_pdf,
)

MAX_BYTES = 1024


def test_file_of_exactly_max_bytes_is_accepted() -> None:
    data = b"%PDF-" + b"0" * (MAX_BYTES - 5)
    validate_pdf_upload("resume.pdf", data, MAX_BYTES)


def test_one_byte_over_the_cap_is_rejected() -> None:
    data = b"%PDF-" + b"0" * (MAX_BYTES - 4)
    with pytest.raises(FileTooLargeError):
        validate_pdf_upload("resume.pdf", data, MAX_BYTES)


def test_uppercase_extension_is_accepted() -> None:
    validate_pdf_upload("RESUME.PDF", b"%PDF-1.4 data", MAX_BYTES)


def test_missing_filename_is_rejected() -> None:
    with pytest.raises(UnsupportedFileTypeError):
        validate_pdf_upload("", b"%PDF-1.4 data", MAX_BYTES)


def test_empty_data_is_rejected() -> None:
    with pytest.raises(ValidationError):
        validate_pdf_upload("resume.pdf", b"", MAX_BYTES)


def test_inspect_rejects_encrypted_pdf() -> None:
    with pytest.raises(EncryptedPDFError):
        inspect_pdf_structure(build_encrypted_pdf(), max_pages=10)


def test_inspect_rejects_pdf_over_page_limit() -> None:
    data = build_pdf(["page one", "page two", "page three"])
    with pytest.raises(PageLimitExceededError, match="3 pages"):
        inspect_pdf_structure(data, max_pages=2)


def test_inspect_accepts_pdf_at_page_limit() -> None:
    data = build_pdf(["page one", "page two"])
    inspect_pdf_structure(data, max_pages=2)


def test_inspect_rejects_javascript_pdf() -> None:
    with pytest.raises(JavaScriptPDFError):
        inspect_pdf_structure(build_js_pdf(), max_pages=10)


def test_inspect_lets_unreadable_data_through_for_the_parser() -> None:
    inspect_pdf_structure(build_corrupt_pdf(), max_pages=10)
    inspect_pdf_structure(b"%PDF-not really", max_pages=10)
