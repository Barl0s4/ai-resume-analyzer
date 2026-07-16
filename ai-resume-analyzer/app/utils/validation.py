"""Upload validation: cheap byte checks plus PDF structure inspection."""

from io import BytesIO
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from app.utils.exceptions import (
    EncryptedPDFError,
    FileTooLargeError,
    JavaScriptPDFError,
    PageLimitExceededError,
    UnsupportedFileTypeError,
    ValidationError,
)

PDF_MAGIC = b"%PDF-"


def has_pdf_extension(filename: str) -> bool:
    return Path(filename).suffix.lower() == ".pdf"


def has_pdf_magic_bytes(data: bytes) -> bool:
    return data.startswith(PDF_MAGIC)


def validate_pdf_upload(filename: str, data: bytes, max_bytes: int) -> None:
    """Byte-level checks only; PDF-object checks live in inspect_pdf_structure."""
    if not filename or not has_pdf_extension(filename):
        raise UnsupportedFileTypeError("only .pdf files are accepted")
    if not data:
        raise ValidationError("uploaded file is empty")
    if len(data) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise FileTooLargeError(f"file exceeds the {max_mb} MB upload limit")
    if not has_pdf_magic_bytes(data):
        raise UnsupportedFileTypeError("file is not a valid PDF (bad magic bytes)")


def _resolve(obj: Any) -> Any:
    return obj.get_object() if hasattr(obj, "get_object") else obj


def _has_javascript(reader: PdfReader) -> bool:
    try:
        root = _resolve(reader.trailer.get("/Root"))
        if root is None:
            return False
        names = _resolve(root.get("/Names"))
        if names is not None and "/JavaScript" in names:
            return True
        open_action = _resolve(root.get("/OpenAction"))
        return (
            isinstance(open_action, dict)
            and str(open_action.get("/S")) == "/JavaScript"
        )
    except Exception:
        return False


def inspect_pdf_structure(data: bytes, max_pages: int) -> None:
    """Reject encrypted, over-long, and JavaScript-bearing PDFs.

    Parses PDF object structure, so callers must wrap this in
    parser.run_with_timeout. Files pypdf cannot read at all pass through
    silently — the parsing service classifies those (ParseError or a
    successful pdfplumber fallback).
    """
    try:
        reader = PdfReader(BytesIO(data), strict=False)
    except Exception:
        return
    if reader.is_encrypted:
        raise EncryptedPDFError("encrypted PDFs are not supported")
    try:
        page_count = len(reader.pages)
    except Exception:
        return
    if page_count > max_pages:
        raise PageLimitExceededError(
            f"PDF has {page_count} pages; the limit is {max_pages}"
        )
    if _has_javascript(reader):
        raise JavaScriptPDFError("PDFs containing JavaScript are not supported")
