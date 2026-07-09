"""Models describing an uploaded and preprocessed file.

These sit alongside the MTO domain models but describe the *ingest* side: what
was uploaded and the outcome of normalising it. They are deliberately free of
any AI concern.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import ProcessingStatus, ResponseMode
from app.models.mto import MTOResult


class FileMetadata(BaseModel):
    """Descriptive metadata about an uploaded and processed drawing.

    Populated by the preprocessing pipeline. Dimensions refer to the
    *normalized* image (what downstream AI will actually see).
    """

    original_filename: str = Field(
        description="Client-supplied filename (sanitised for display only).",
        examples=["isometric-1001.pdf"],
    )
    content_type: str = Field(description="Detected MIME type.", examples=["application/pdf"])
    size_bytes: int = Field(ge=0, description="Size of the original upload in bytes.")
    image_width: int = Field(ge=1, description="Width of the normalized image in pixels.")
    image_height: int = Field(ge=1, description="Height of the normalized image in pixels.")
    page_count: int = Field(
        ge=1,
        default=1,
        description="Number of pages in the source (1 for images; PDFs may have more).",
    )
    uploaded_at: datetime = Field(description="Server-side receipt timestamp (UTC).")
    processing_ms: float = Field(
        ge=0.0, description="Wall-clock time spent preprocessing, in milliseconds."
    )


class ExtractResponse(BaseModel):
    """Response envelope for ``POST /api/v1/extract``.

    Carries processing ``status`` and ``mode`` alongside the extracted MTO. The
    nullable ``result`` also lets an asynchronous, job-based flow reuse this exact
    shape later (returning ``PROCESSING`` with ``result=None``) without a
    breaking change.
    """

    status: ProcessingStatus = Field(
        default=ProcessingStatus.COMPLETED,
        description="Lifecycle status of the request.",
    )
    mode: ResponseMode = Field(description="Which extraction backend produced the result.")
    file: FileMetadata = Field(description="Metadata about the processed upload.")
    result: MTOResult | None = Field(
        default=None,
        description="The extracted MTO. Null while a job is still processing.",
    )
    warnings: list[str] = Field(
        default_factory=list, description="Non-fatal issues encountered during processing."
    )
