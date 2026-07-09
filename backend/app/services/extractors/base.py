"""The AI-extraction abstraction.

The rest of the application depends on :class:`MTOExtractor` — a Protocol — and
never on any concrete provider SDK. Gemini and Mock are interchangeable
implementations; adding a new provider (OpenAI, Claude, a local model) means
writing one class that satisfies this Protocol, with no changes to the pipeline.

``extract`` returns an :class:`ExtractionOutcome`, which carries the loose
``RawExtraction`` plus the mode that actually produced it and any non-fatal
warnings (e.g. a runtime fallback from Gemini to Mock). This keeps graceful
degradation an explicit part of the contract rather than a hidden side effect.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from app.models.enums import ResponseMode
from app.models.extraction import RawExtraction
from app.services.upload import ProcessedImage


@dataclass(frozen=True)
class ExtractionOutcome:
    """Result of an extraction attempt."""

    raw: RawExtraction
    mode: ResponseMode
    warnings: list[str] = field(default_factory=list)


@runtime_checkable
class MTOExtractor(Protocol):
    """Interface for any component that turns an image into a raw extraction."""

    @property
    def mode(self) -> ResponseMode:
        """Which backend this extractor represents."""
        ...

    def extract(self, image: ProcessedImage) -> ExtractionOutcome:
        """Extract raw MTO data from a normalized drawing.

        Implementations must not raise on ordinary provider failures — they
        should either recover (e.g. fall back) or raise
        :class:`~app.core.exceptions.ExtractionError`, which the API layer maps
        to a structured response.
        """
        ...
