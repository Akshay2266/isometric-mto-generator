"""API response envelopes.

Every endpoint returns one of these shapes — never a bare dict or an ad-hoc
structure. Standardising envelopes means the frontend can rely on a small,
known set of contracts for success, error, and validation-error cases.

``ErrorResponse`` and ``HealthResponse`` are defined in ``common.py`` (they were
needed by the core error handler before the domain layer existed). They are
re-exported here so consumers have a single import surface for responses.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.common import ErrorResponse, HealthResponse
from app.models.enums import ProcessingStatus, ResponseMode
from app.models.mto import MTOResult

__all__ = [
    "ErrorResponse",
    "HealthResponse",
    "CompleteMTOResponse",
    "ValidationErrorResponse",
    "FieldError",
    "CSVExportMetadata",
]


class CompleteMTOResponse(BaseModel):
    """The single success envelope for a completed MTO extraction.

    Carries processing ``status`` and ``mode`` alongside the result so that:
      * the frontend can render the "Mock Data" badge from ``mode``;
      * an asynchronous, job-based flow can reuse this exact shape later
        (returning ``PROCESSING`` with ``result=None``) without a breaking change.
    """

    status: ProcessingStatus = Field(
        default=ProcessingStatus.COMPLETED,
        description="Lifecycle status of the extraction request.",
    )
    mode: ResponseMode = Field(description="Which extraction backend produced this result.")
    result: MTOResult | None = Field(
        default=None,
        description="The extracted MTO. Null while a job is still processing.",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-fatal issues (e.g. low-confidence or inconsistent rows).",
    )


class FieldError(BaseModel):
    """A single field-level validation problem."""

    field: str = Field(description="Dotted path to the offending field.", examples=["items.0.quantity"])
    message: str = Field(description="Why the field is invalid.", examples=["must be non-negative"])


class ValidationErrorResponse(BaseModel):
    """Error envelope specialised for request-validation failures.

    Shares the ``code`` / ``message`` shape of :class:`ErrorResponse` but adds a
    structured, per-field breakdown so the frontend can highlight exactly what
    went wrong.
    """

    code: str = Field(default="validation_error", description="Stable error code.")
    message: str = Field(
        default="One or more fields failed validation.",
        description="Human-readable summary.",
    )
    errors: list[FieldError] = Field(
        default_factory=list, description="Per-field validation problems."
    )


class CSVExportMetadata(BaseModel):
    """Descriptor for a generated CSV export.

    The CSV bytes stream separately (later milestone); this model documents the
    accompanying metadata a client needs to save/label the file.
    """

    filename: str = Field(description="Suggested download filename.", examples=["mto_ISO-1001-A.csv"])
    row_count: int = Field(ge=0, description="Number of data rows in the CSV.")
    content_type: str = Field(default="text/csv", description="MIME type of the export.")
