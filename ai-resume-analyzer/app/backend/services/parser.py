"""PDF text extraction: pypdf primary, pdfplumber fallback, strict timeout."""

import logging
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from io import BytesIO

import pdfplumber
from pypdf import PdfReader

from app.utils.exceptions import ParseError

logger = logging.getLogger(__name__)


def _extract_with_pypdf(data: bytes) -> str:
    reader = PdfReader(BytesIO(data), strict=False)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_with_pdfplumber(data: bytes) -> str:
    with pdfplumber.open(BytesIO(data)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _extract(data: bytes) -> str:
    try:
        text = _extract_with_pypdf(data)
        if text.strip():
            return text
        logger.info("pypdf returned no text, falling back to pdfplumber")
    except Exception as exc:
        logger.warning("pypdf failed (%s), falling back to pdfplumber", exc)

    try:
        text = _extract_with_pdfplumber(data)
    except Exception as exc:
        raise ParseError(f"could not parse PDF: {exc}") from exc
    if not text.strip():
        raise ParseError("PDF contains no extractable text")
    return text


def extract_text(data: bytes, timeout_seconds: float) -> str:
    """Extract raw text from PDF bytes, raising ParseError on failure or timeout."""
    # No context manager: shutdown(wait=True) would block on a stuck parse,
    # defeating the timeout.
    executor = ThreadPoolExecutor(max_workers=1)
    try:
        future = executor.submit(_extract, data)
        try:
            return future.result(timeout=timeout_seconds)
        except FutureTimeoutError as exc:
            raise ParseError(
                f"PDF parsing timed out after {timeout_seconds:g}s"
            ) from exc
    finally:
        executor.shutdown(wait=False, cancel_futures=True)
