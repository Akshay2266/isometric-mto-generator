"""Normalization: convert a loose ``RawExtraction`` into a canonical ``MTOResult``.

This stage is deterministic and contains no AI calls — it is the "don't trust
the AI" layer. It:

  * maps free-text categories / units / end-types onto the domain enums,
    defaulting to ``Unknown`` rather than rejecting;
  * fills sensible defaults (quantity, unit) and clamps confidence;
  * applies business rules — deriving companion gaskets and bolt sets for
    flanged joints, which an isometric implies but rarely lists explicitly;
  * numbers the items and computes the summary roll-up;
  * accumulates non-fatal warnings for the response's warnings channel.

Because it is a pure transformation over Pydantic models, it is fully testable
without any provider or network.
"""

from __future__ import annotations

from app.models.enums import EndType, MaterialCategory, Unit
from app.models.extraction import RawExtraction, RawItem, RawMetadata
from app.models.mto import DrawingMetadata, MTOItem, MTOResult, Summary

# --- lookup tables ----------------------------------------------------------

# Common synonyms the model may emit, mapped to our canonical categories.
_CATEGORY_SYNONYMS: dict[str, MaterialCategory] = {
    "pipe": MaterialCategory.PIPE,
    "elbow": MaterialCategory.FITTING,
    "tee": MaterialCategory.FITTING,
    "reducer": MaterialCategory.FITTING,
    "cap": MaterialCategory.FITTING,
    "fitting": MaterialCategory.FITTING,
    "flange": MaterialCategory.FLANGE,
    "valve": MaterialCategory.VALVE,
    "gasket": MaterialCategory.GASKET,
    "bolt": MaterialCategory.BOLT,
    "boltset": MaterialCategory.BOLT,
    "stud": MaterialCategory.BOLT,
    "support": MaterialCategory.SUPPORT,
    "instrument": MaterialCategory.INSTRUMENT,
}

_DEFAULT_CONFIDENCE = 0.5


def _to_category(value: str | None) -> MaterialCategory:
    if not value:
        return MaterialCategory.UNKNOWN
    key = value.strip().lower().replace(" ", "").replace("-", "")
    if key in _CATEGORY_SYNONYMS:
        return _CATEGORY_SYNONYMS[key]
    # Try an exact enum-value match (e.g. the model echoes "Support").
    for category in MaterialCategory:
        if category.value.lower() == value.strip().lower():
            return category
    return MaterialCategory.UNKNOWN


def _to_end_type(value: str | None) -> EndType | None:
    if not value:
        return None
    candidate = value.strip().upper()
    for end_type in EndType:
        if end_type.value.upper() == candidate:
            return end_type
    return EndType.UNKNOWN


def _to_unit(value: str | None, category: MaterialCategory) -> Unit:
    if value:
        candidate = value.strip().upper()
        for unit in Unit:
            if unit.value.upper() == candidate:
                return unit
    # No/unknown unit: metres for pipe, each for everything else.
    return Unit.M if category.is_continuous else Unit.EA


def _normalise_metadata(raw: RawMetadata) -> DrawingMetadata:
    # DrawingMetadata already strips/blanks fields via its own validators.
    return DrawingMetadata(
        drawing_number=raw.drawing_number,
        line_number=raw.line_number,
        revision=raw.revision,
        sheet=raw.sheet,
        project=raw.project,
        service=raw.service,
    )


def _normalise_item(raw: RawItem, item_number: int) -> MTOItem:
    category = _to_category(raw.category)
    unit = _to_unit(raw.unit, category)
    quantity = raw.quantity if raw.quantity is not None and raw.quantity >= 0 else 0.0
    confidence = raw.confidence if raw.confidence is not None else _DEFAULT_CONFIDENCE
    description = (raw.description or "").strip() or f"Unspecified {category.value.lower()}"

    return MTOItem(
        item_number=item_number,
        category=category,
        description=description,
        pipe_size=raw.pipe_size,
        schedule=raw.schedule,
        material=raw.material,
        end_type=_to_end_type(raw.end_type),
        quantity=quantity,
        unit=unit,
        length_m=raw.length_m if category.is_continuous else None,
        confidence=confidence,  # clamped by MTOItem's own validator
        remarks=raw.remarks,
    )


def _derive_flange_companions(items: list[MTOItem]) -> list[MTOItem]:
    """Derive one gasket and one bolt set per flanged joint.

    A flange on an isometric implies a gasket and a bolt set at that joint,
    which drawings rarely list as separate rows. We add them deterministically so
    the MTO is buildable. Derived rows are marked in ``remarks`` and carry a
    modest confidence to signal they were inferred, not observed.
    """
    derived: list[MTOItem] = []
    for item in items:
        if item.category is not MaterialCategory.FLANGE:
            continue
        flange_qty = item.quantity or 0.0
        if flange_qty <= 0:
            continue
        size = f' {item.pipe_size}' if item.pipe_size else ""
        derived.append(
            MTOItem(
                item_number=1,  # renumbered later by MTOResult
                category=MaterialCategory.GASKET,
                description=f"Gasket for flanged joint{size}".strip(),
                pipe_size=item.pipe_size,
                quantity=flange_qty,
                unit=Unit.EA,
                confidence=0.6,
                remarks="Derived from flanged joint.",
            )
        )
        derived.append(
            MTOItem(
                item_number=1,
                category=MaterialCategory.BOLT,
                description=f"Bolt set for flanged joint{size}".strip(),
                pipe_size=item.pipe_size,
                quantity=flange_qty,
                unit=Unit.SET,
                confidence=0.6,
                remarks="Derived from flanged joint.",
            )
        )
    return derived


def normalise_extraction(raw: RawExtraction) -> tuple[MTOResult, list[str]]:
    """Convert a raw extraction into a canonical result plus warnings.

    Returns:
        A tuple of ``(MTOResult, warnings)``. ``warnings`` collects non-fatal
        consistency issues surfaced by the domain model.
    """
    items = [_normalise_item(raw_item, index) for index, raw_item in enumerate(raw.items, start=1)]
    items.extend(_derive_flange_companions(items))

    warnings: list[str] = []
    for item in items:
        warnings.extend(item.consistency_warnings)
    if not items:
        warnings.append("No materials were identified in the drawing.")

    result = MTOResult(
        metadata=_normalise_metadata(raw.metadata),
        items=items,
        summary=Summary.from_items(items),
    )
    # MTOResult renumbers items on construction; recompute the summary against
    # the final, renumbered list so counts and totals are authoritative.
    result.summary = Summary.from_items(result.items)
    return result, warnings
