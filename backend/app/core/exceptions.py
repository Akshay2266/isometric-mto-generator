"""Domain exception hierarchy.

Business logic raises these instead of returning ad-hoc errors or leaking
library exceptions. A single global handler (see ``core/handlers.py``) maps
any ``AppException`` to a structured ``ErrorResponse``. This is what makes the
"never crash / always structured error" requirement *structural* rather than
something we remember to do at every call site.
"""

from __future__ import annotations


class AppException(Exception):
    """Base class for all expected, handled application errors.

    Attributes:
        code:    Stable, machine-readable error code (frontend can branch on it).
        message: Human-readable, safe-to-display message.
        status_code: HTTP status the API layer should return.
    """

    code: str = "app_error"
    status_code: int = 500

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ValidationError(AppException):
    """The uploaded file failed validation (wrong type or too large)."""

    code = "validation_error"
    status_code = 400


class FileProcessingError(AppException):
    """A valid-looking file could not be read/decoded (e.g. corrupt PDF)."""

    code = "file_processing_error"
    status_code = 422


class ExtractionError(AppException):
    """The AI extraction step failed (timeout, or malformed model output)."""

    code = "extraction_error"
    status_code = 502


class CsvGenerationError(AppException):
    """Serialising the MTO result to CSV failed."""

    code = "csv_generation_error"
    status_code = 500
