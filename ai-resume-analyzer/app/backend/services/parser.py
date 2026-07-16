"""PDF text extraction: pypdf primary, pdfplumber fallback, strict timeout."""

import logging
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from functools import partial
from io import BytesIO
from typing import TypeVar

import pdfplumber
from pypdf import PdfReader

from app.utils.exceptions import AppError, EncryptedPDFError, ParseError

logger = logging.getLogger(__name__)

T = TypeVar("T")

# A stuck parse cannot be killed, only abandoned (Python threads are not
# cancellable), so a shared bounded pool caps leaked threads at _MAX_WORKERS
# instead of one per timed-out request. The upload size and page limits keep
# pathological inputs out of the pool in the first place.
_MAX_WORKERS = 4
_executor: ThreadPoolExecutor | None = None
_executor_lock = threading.Lock()


def _get_executor() -> ThreadPoolExecutor:
    global _executor
    with _executor_lock:
        if _executor is None:
            _executor = ThreadPoolExecutor(
                max_workers=_MAX_WORKERS, thread_name_prefix="pdf-parse"
            )
        return _executor


def run_with_timeout(fn: Callable[[], T], timeout_seconds: float, task_name: str) -> T:
    """Run fn on the shared parser pool, raising ParseError on timeout."""
    future = _get_executor().submit(fn)
    try:
        return future.result(timeout=timeout_seconds)
    except FutureTimeoutError as exc:
        future.cancel()
        raise ParseError(f"{task_name} timed out after {timeout_seconds:g}s") from exc


def _extract_with_pypdf(data: bytes) -> str:
    reader = PdfReader(BytesIO(data), strict=False)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_with_pdfplumber(data: bytes) -> str:
    with pdfplumber.open(BytesIO(data)) as pdf:
        # pdfminer silently decrypts empty-password PDFs, which would bypass
        # the encrypted-PDF rejection when pypdf could not read the file.
        if getattr(pdf.doc, "encryption", None) is not None:
            raise EncryptedPDFError("encrypted PDFs are not supported")
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _extract(data: bytes) -> str:
    try:
        text = _extract_with_pypdf(data)
        if text.strip():
            return text
        logger.info("pypdf returned no text, falling back to pdfplumber")
    except AppError:
        raise
    except Exception as exc:
        logger.warning("pypdf failed (%s), falling back to pdfplumber", exc)

    try:
        text = _extract_with_pdfplumber(data)
    except AppError:
        raise
    except Exception as exc:
        raise ParseError(f"could not parse PDF: {exc}") from exc
    if not text.strip():
        raise ParseError("PDF contains no extractable text")
    return text


def extract_text(data: bytes, timeout_seconds: float) -> str:
    """Extract raw text from PDF bytes, raising ParseError on failure or timeout."""
    return run_with_timeout(partial(_extract, data), timeout_seconds, "PDF parsing")
