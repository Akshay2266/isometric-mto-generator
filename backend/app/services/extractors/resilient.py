"""Resilient extractor: real provider with automatic mock fallback.

Wraps a primary (real) extractor. If the primary raises
:class:`ExtractionError` at request time — a timeout, network failure, or
malformed response — this transparently falls back to the mock extractor and
records a warning, so the request still succeeds with clearly-labelled sample
data instead of failing.

This is what makes "if the AI is unavailable, switch to mock mode" a structural
guarantee rather than scattered try/except blocks, while keeping the fallback
*honest*: the response's ``mode`` becomes ``mock`` and a warning explains why.
"""

from __future__ import annotations

import logging

from app.core.exceptions import ExtractionError
from app.models.enums import ResponseMode
from app.services.extractors.base import ExtractionOutcome, MTOExtractor
from app.services.extractors.mock import MockExtractor
from app.services.upload import ProcessedImage

logger = logging.getLogger(__name__)


class ResilientExtractor:
    """Runs a primary extractor, falling back to mock on failure."""

    def __init__(self, primary: MTOExtractor, fallback: MockExtractor | None = None) -> None:
        self._primary = primary
        self._fallback = fallback or MockExtractor()

    @property
    def mode(self) -> ResponseMode:
        # Advertises the primary's mode; the actual mode used is reported per
        # request on the returned outcome (it may differ after a fallback).
        return self._primary.mode

    def extract(self, image: ProcessedImage) -> ExtractionOutcome:
        try:
            return self._primary.extract(image)
        except ExtractionError as exc:
            logger.warning("Primary extractor failed (%s); falling back to mock", exc)
            outcome = self._fallback.extract(image)
            return ExtractionOutcome(
                raw=outcome.raw,
                mode=ResponseMode.MOCK,
                warnings=[
                    "AI extraction was unavailable; showing sample data instead.",
                    *outcome.warnings,
                ],
            )
