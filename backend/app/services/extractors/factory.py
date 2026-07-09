"""Extractor factory — the single provider-selection decision point.

Given :class:`Settings`, this returns the correct :class:`MTOExtractor`:

  * mock mode (no key, or ``FORCE_MOCK``)  → :class:`MockExtractor`
  * a key is configured                    → :class:`GeminiExtractor` wrapped in
                                             :class:`ResilientExtractor` (mock
                                             fallback on runtime failure)

Centralising the choice here means no other module contains an "if mock" branch.
Adding a provider is a change in this one function.
"""

from __future__ import annotations

import logging

from app.config.settings import Settings
from app.services.extractors.base import MTOExtractor
from app.services.extractors.mock import MockExtractor
from app.services.extractors.resilient import ResilientExtractor

logger = logging.getLogger(__name__)


def build_extractor(settings: Settings) -> MTOExtractor:
    """Construct the extractor appropriate for the current configuration."""
    if settings.is_mock_mode:
        logger.info("Extractor selected: mock (no API key or FORCE_MOCK set)")
        return MockExtractor()

    # Import Gemini lazily so mock-only deployments never touch the SDK path.
    from app.services.extractors.gemini import GeminiExtractor

    logger.info("Extractor selected: gemini (with mock fallback)")
    return ResilientExtractor(primary=GeminiExtractor(settings))
