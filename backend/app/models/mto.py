"""Core MTO domain models.

This module is the single source of truth for the shape of extracted data.
Both the on-screen table and the exported CSV derive from :class:`MTOResult`,
so they can never disagree.

Design stance on validation:
  * **Hard invariants** (no negative quantities/lengths, confidence within
    range) are enforced as validators — violating them is genuinely invalid.
  * **Soft, domain-heuristic rules** (e.g. "only pipes have a length") are NOT
    hard failures. The AI can be slightly wrong, and rejecting an entire MTO
    because one flange carried a stray length would violate the system's
    "degrade gracefully" principle. Such issues are surfaced as *warnings*
    (see :meth:`MTOItem.consistency_warnings`) rather than raised as errors.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import EndType, MaterialCategory, Unit
from app.models.validators import clamp_confidence, normalise_optional_text


class BoundingBox(BaseModel):
    """Normalised location of an item on the source drawing.

    Coordinates are fractions in ``[0, 1]`` relative to image width/height, so
    they remain valid regardless of the image's pixel dimensions. Optional and
    unused today — present so confidence heatmaps and click-to-locate features
    can be added later without a schema change.
    """

    model_config = ConfigDict(frozen=True)

    x: float = Field(ge=0.0, le=1.0, description="Left edge (fraction of width).")
    y: float = Field(ge=0.0, le=1.0, description="Top edge (fraction of height).")
    width: float = Field(ge=0.0, le=1.0, description="Width as a fraction of image width.")
    height: float = Field(ge=0.0, le=1.0, description="Height as a fraction of image height.")


class DrawingMetadata(BaseModel):
    """Title-block and identifying metadata extracted from the drawing.

    Every field is optional: a drawing may be missing any of these, and a
    missing title block must never fail extraction.
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    drawing_number: str | None = Field(
        default=None,
        description="Drawing / sheet number from the title block.",
        examples=["ISO-1001-A"],
    )
    line_number: str | None = Field(
        default=None,
        description="Pipeline line number.",
        examples=["6\"-P-1503-A1A"],
    )
    revision: str | None = Field(default=None, description="Drawing revision.", examples=["R2"])
    sheet: str | None = Field(default=None, description="Sheet reference.", examples=["1 of 2"])
    project: str | None = Field(default=None, description="Project name or number.")
    service: str | None = Field(default=None, description="Line service / fluid.", examples=["Crude Oil"])

    @field_validator("*", mode="after")
    @classmethod
    def _blank_to_none(cls, value: str | None) -> str | None:
        """Collapse empty/whitespace-only strings to ``None`` across all fields."""
        return normalise_optional_text(value)


class MTOItem(BaseModel):
    """A single line in the Material Take-Off.

    Represents one material with its engineering attributes and a per-item
    confidence score reflecting how certain the extractor is about this row.
    """

    model_config = ConfigDict(str_strip_whitespace=True)

    item_number: int = Field(
        ge=1,
        description="1-based sequence number of this row in the MTO.",
        examples=[1],
    )
    category: MaterialCategory = Field(description="High-level material category.")
    description: str = Field(
        min_length=1,
        description="Human-readable description of the material.",
        examples=['90° Long Radius Elbow, ASTM A234 WPB'],
    )

    # --- Engineering attributes (optional; not every item has every field) ---
    pipe_size: str | None = Field(
        default=None,
        description="Nominal pipe size (NPS), kept as text to preserve fractions.",
        examples=['6"', '1-1/2"'],
    )
    schedule: str | None = Field(
        default=None, description="Pipe schedule / wall thickness.", examples=["SCH 40", "STD"]
    )
    material: str | None = Field(
        default=None, description="Material specification.", examples=["ASTM A106 Gr.B"]
    )
    end_type: EndType | None = Field(default=None, description="End / connection type.")

    # --- Quantity -----------------------------------------------------------
    quantity: float = Field(
        ge=0.0,
        description="Quantity in the given unit. Non-negative.",
        examples=[2],
    )
    unit: Unit = Field(description="Unit of measure for the quantity.")
    length_m: float | None = Field(
        default=None,
        ge=0.0,
        description="Length in metres. Applies to continuous items (pipe) only.",
        examples=[3.5],
    )

    # --- Provenance / quality ----------------------------------------------
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Extractor confidence for this row, from 0.0 to 1.0.",
        examples=[0.92],
    )
    remarks: str | None = Field(default=None, description="Free-text notes.")

    # --- Future-proofing (optional, unused today) --------------------------
    page: int | None = Field(
        default=None, ge=1, description="Source page number (for multi-page drawings)."
    )
    bounding_box: BoundingBox | None = Field(
        default=None, description="Location on the source drawing, if known."
    )

    @field_validator("confidence", mode="after")
    @classmethod
    def _clamp_confidence(cls, value: float) -> float:
        return clamp_confidence(value)

    @field_validator("pipe_size", "schedule", "material", "remarks", mode="after")
    @classmethod
    def _blank_to_none(cls, value: str | None) -> str | None:
        return normalise_optional_text(value)

    @property
    def consistency_warnings(self) -> list[str]:
        """Non-fatal domain-heuristic issues for this row.

        These are *advisory*. The normalization stage (a later milestone)
        collects them into the response's ``warnings`` channel rather than
        raising — a slightly inconsistent row still appears in the MTO.
        """
        warnings: list[str] = []
        is_pipe = self.category.is_continuous

        if is_pipe and self.length_m is None:
            warnings.append(f"Item {self.item_number}: pipe has no length.")
        if not is_pipe and self.length_m is not None:
            warnings.append(
                f"Item {self.item_number}: non-pipe item ({self.category.value}) "
                "carries a length, which is unusual."
            )
        return warnings


class Summary(BaseModel):
    """Aggregated roll-up of an MTO, for the summary cards."""

    total_items: int = Field(ge=0, description="Number of MTO line items.")
    total_pipe_length_m: float = Field(
        ge=0.0, default=0.0, description="Sum of pipe lengths in metres."
    )
    category_counts: dict[MaterialCategory, int] = Field(
        default_factory=dict,
        description="Count of items per material category.",
    )
    average_confidence: float = Field(
        ge=0.0, le=1.0, default=0.0, description="Mean confidence across all items."
    )

    @classmethod
    def from_items(cls, items: list[MTOItem]) -> Summary:
        """Derive a summary from the given items.

        Computing the roll-up here (rather than letting callers hand-set the
        fields) guarantees the summary can never drift from the items it
        describes.
        """
        total_pipe_length = sum(
            item.length_m or 0.0 for item in items if item.category.is_continuous
        )
        category_counts: dict[MaterialCategory, int] = {}
        for item in items:
            category_counts[item.category] = category_counts.get(item.category, 0) + 1

        average_confidence = (
            round(sum(item.confidence for item in items) / len(items), 3) if items else 0.0
        )
        return cls(
            total_items=len(items),
            total_pipe_length_m=round(total_pipe_length, 3),
            category_counts=category_counts,
            average_confidence=average_confidence,
        )


class MTOResult(BaseModel):
    """The canonical, validated result of processing one drawing.

    This is the domain object the API envelope wraps and from which the CSV is
    generated. It is intentionally free of any transport/HTTP concern.
    """

    metadata: DrawingMetadata = Field(description="Title-block / drawing metadata.")
    items: list[MTOItem] = Field(default_factory=list, description="The MTO line items.")
    summary: Summary = Field(description="Aggregated roll-up of the items.")

    @field_validator("items", mode="after")
    @classmethod
    def _renumber_items(cls, items: list[MTOItem]) -> list[MTOItem]:
        """Guarantee contiguous 1-based item numbers regardless of input order.

        The extractor may omit or duplicate item numbers. Renumbering here keeps
        the MTO's primary display column authoritative and gap-free.
        """
        for index, item in enumerate(items, start=1):
            if item.item_number != index:
                item.item_number = index
        return items
