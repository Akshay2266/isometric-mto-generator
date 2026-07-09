"""AI extraction subsystem.

Turns a normalized :class:`~app.services.upload.ProcessedImage` into a loose
:class:`~app.models.extraction.RawExtraction`, behind a provider-agnostic
interface. Use :func:`build_extractor` to obtain the configured implementation.
"""

from __future__ import annotations

from app.services.extractors.base import ExtractionOutcome, MTOExtractor
from app.services.extractors.factory import build_extractor
from app.services.extractors.mock import MockExtractor
from app.services.extractors.resilient import ResilientExtractor

__all__ = [
    "MTOExtractor",
    "ExtractionOutcome",
    "MockExtractor",
    "ResilientExtractor",
    "build_extractor",
]
