"""Domain and API models.

Public import surface for the whole application. Import from ``app.models``
directly (e.g. ``from app.models import MTOItem``) rather than reaching into the
individual sub-modules — this keeps call sites decoupled from file layout.
"""

from __future__ import annotations

from app.models.common import ErrorResponse, HealthResponse
from app.models.enums import (
    EndType,
    MaterialCategory,
    ProcessingStatus,
    ResponseMode,
    Unit,
)
from app.models.export import CsvExportRequest
from app.models.extraction import RawExtraction, RawItem, RawMetadata
from app.models.mto import (
    BoundingBox,
    DrawingMetadata,
    MTOItem,
    MTOResult,
    Summary,
)
from app.models.responses import (
    CompleteMTOResponse,
    CSVExportMetadata,
    FieldError,
    ValidationErrorResponse,
)
from app.models.upload import ExtractResponse, FileMetadata

__all__ = [
    # Enums
    "MaterialCategory",
    "EndType",
    "Unit",
    "ProcessingStatus",
    "ResponseMode",
    # Domain
    "BoundingBox",
    "DrawingMetadata",
    "MTOItem",
    "Summary",
    "MTOResult",
    # Responses
    "ErrorResponse",
    "HealthResponse",
    "CompleteMTOResponse",
    "ValidationErrorResponse",
    "FieldError",
    "CSVExportMetadata",
    # Upload / preprocessing
    "FileMetadata",
    "ExtractResponse",
    # CSV export
    "CsvExportRequest",
    # AI extraction (loose schema)
    "RawExtraction",
    "RawItem",
    "RawMetadata",
]
