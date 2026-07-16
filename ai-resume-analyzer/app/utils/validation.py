"""Upload file validation: extension, magic bytes, size cap, encryption."""

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from app.utils.exceptions import (
    EncryptedPDFError,
    FileTooLargeError,
    UnsupportedFileTypeError,
    ValidationError,
)

PDF_MAGIC = b"%PDF-"


def has_pdf_extension(filename: str) -> bool:
    return Path(filename).suffix.lower() == ".pdf"


def has_pdf_magic_bytes(data: bytes) -> bool:
    return data.startswith(PDF_MAGIC)


def is_encrypted_pdf(data: bytes) -> bool:
    """True if the PDF declares encryption; unreadable files return False
    so the parser can raise a proper ParseError instead."""
    try:
        return PdfReader(BytesIO(data), strict=False).is_encrypted
    except Exception:
        return False


def validate_pdf_upload(filename: str, data: bytes, max_bytes: int) -> None:
    """Run all upload checks, raising the matching AppError subclass."""
    if not filename or not has_pdf_extension(filename):
        raise UnsupportedFileTypeError("only .pdf files are accepted")
    if not data:
        raise ValidationError("uploaded file is empty")
    if len(data) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise FileTooLargeError(f"file exceeds the {max_mb} MB upload limit")
    if not has_pdf_magic_bytes(data):
        raise UnsupportedFileTypeError("file is not a valid PDF (bad magic bytes)")
    if is_encrypted_pdf(data):
        raise EncryptedPDFError("encrypted PDFs are not supported")
