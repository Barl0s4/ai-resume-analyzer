"""Custom exceptions mapped to HTTP codes in one FastAPI exception handler."""


class AppError(Exception):
    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    status_code = 400
    code = "validation_error"


class UnsupportedFileTypeError(ValidationError):
    status_code = 415
    code = "unsupported_file_type"


class FileTooLargeError(ValidationError):
    status_code = 413
    code = "file_too_large"


class EncryptedPDFError(ValidationError):
    status_code = 400
    code = "encrypted_pdf"


class PageLimitExceededError(ValidationError):
    status_code = 400
    code = "page_limit_exceeded"


class JavaScriptPDFError(ValidationError):
    status_code = 400
    code = "javascript_pdf"


class ParseError(AppError):
    status_code = 422
    code = "parse_error"


class LLMError(AppError):
    status_code = 502
    code = "llm_error"
