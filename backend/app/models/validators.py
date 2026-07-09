"""Reusable validation helpers.

These are plain functions (not Pydantic-specific) so they can be unit-tested in
isolation and shared by any model's validators. Keeping them here prevents the
same rule being re-implemented — and subtly diverging — across models.
"""

from __future__ import annotations

# Confidence is a probability-like score in the closed interval [0.0, 1.0].
CONFIDENCE_MIN = 0.0
CONFIDENCE_MAX = 1.0

# Rounding confidence keeps payloads and CSVs tidy without losing meaning.
_CONFIDENCE_DECIMALS = 3


def clamp_confidence(value: float) -> float:
    """Clamp a confidence score into ``[0.0, 1.0]`` and round it.

    We *clamp* rather than *reject* because a slightly out-of-range score from
    the AI (e.g. ``1.02``) should not fail an entire extraction. Truly nonsensical
    inputs are still caught by the field's range constraint before this runs.
    """
    clamped = min(max(value, CONFIDENCE_MIN), CONFIDENCE_MAX)
    return round(clamped, _CONFIDENCE_DECIMALS)


def normalise_optional_text(value: str | None) -> str | None:
    """Trim whitespace and collapse empty strings to ``None``.

    AI and OCR output frequently contains stray whitespace or empty tokens.
    Normalising here keeps optional string fields clean and comparable.
    """
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
