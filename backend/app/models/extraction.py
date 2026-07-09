"""Loose, AI-facing extraction schema.

These models describe **what the vision model observes**, not the final MTO.
They are deliberately permissive:

  * strings rather than enums, so an unrecognised category/unit doesn't reject
    the whole response;
  * almost everything optional, so a partial extraction still validates.

The normalization layer (``pipeline/stages/normalize``) converts a validated
``RawExtraction`` into the canonical :class:`~app.models.mto.MTOResult`,
applying enums, defaults, business rules, and the summary roll-up. Keeping the
AI schema separate from the domain model means the model is responsible only
for *observation* — correctness is our code's responsibility.

This same schema is handed to Gemini as its structured-output ``response_schema``.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class RawMetadata(BaseModel):
    """Loosely-typed title-block metadata as read from the drawing."""

    model_config = ConfigDict(extra="ignore")

    drawing_number: str | None = Field(default=None, description="Drawing / sheet number.")
    line_number: str | None = Field(default=None, description="Pipeline line number.")
    revision: str | None = Field(default=None, description="Drawing revision.")
    sheet: str | None = Field(default=None, description="Sheet reference.")
    project: str | None = Field(default=None, description="Project name or number.")
    service: str | None = Field(default=None, description="Line service / fluid.")


class RawItem(BaseModel):
    """A single observed material line, before normalization.

    ``category``, ``unit``, and ``end_type`` are free strings here; normalization
    maps them onto the domain enums (falling back to ``Unknown`` when needed).
    """

    model_config = ConfigDict(extra="ignore")

    category: str | None = Field(
        default=None, description="Observed category, e.g. 'Pipe', 'Elbow', 'Valve'."
    )
    description: str | None = Field(default=None, description="Free-text material description.")
    pipe_size: str | None = Field(default=None, description="Nominal pipe size, e.g. '6\"'.")
    schedule: str | None = Field(default=None, description="Schedule / wall thickness.")
    material: str | None = Field(default=None, description="Material specification.")
    end_type: str | None = Field(default=None, description="End type, e.g. 'BW', 'FLGD'.")
    quantity: float | None = Field(default=None, description="Observed quantity.")
    unit: str | None = Field(default=None, description="Observed unit, e.g. 'EA', 'M'.")
    length_m: float | None = Field(default=None, description="Length in metres, pipe only.")
    confidence: float | None = Field(
        default=None, description="Model confidence for this row, 0.0-1.0."
    )
    remarks: str | None = Field(default=None, description="Free-text notes.")


class RawExtraction(BaseModel):
    """Top-level structured output the vision model is asked to produce."""

    model_config = ConfigDict(extra="ignore")

    metadata: RawMetadata = Field(
        default_factory=RawMetadata, description="Title-block / drawing metadata."
    )
    items: list[RawItem] = Field(
        default_factory=list, description="Observed material line items."
    )
