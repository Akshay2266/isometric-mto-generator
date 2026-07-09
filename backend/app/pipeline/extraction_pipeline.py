"""Extraction pipeline orchestrator.

Composes the two subsystems built so far into the end-to-end flow:

    upload+preprocess  →  AI extract  →  normalize  →  MTOResult

``UploadPipeline`` owns file handling; the extractor (real or mock) owns AI;
the normalize stage owns business rules. This orchestrator only sequences them
and assembles the response envelope, staying free of any provider or file
detail. It depends on the extractor *interface*, so the provider is
interchangeable.
"""

from __future__ import annotations

import logging

from app.models.enums import ProcessingStatus
from app.models.upload import ExtractResponse
from app.pipeline.stages.normalize import normalise_extraction
from app.services.extractors import MTOExtractor
from app.services.upload import UploadPipeline

logger = logging.getLogger(__name__)


class ExtractionPipeline:
    """Runs a single drawing through upload, extraction, and normalization."""

    def __init__(self, upload_pipeline: UploadPipeline, extractor: MTOExtractor) -> None:
        self._upload = upload_pipeline
        self._extractor = extractor

    def run(self, *, filename: str | None, declared_type: str | None, data: bytes) -> ExtractResponse:
        """Produce a complete :class:`ExtractResponse` for one upload."""
        # 1. Upload + preprocess → normalized image + file metadata.
        processed = self._upload.run(
            filename=filename, declared_type=declared_type, data=data
        )

        # 2. AI extraction (mock or Gemini; may fall back internally).
        outcome = self._extractor.extract(processed)

        # 3. Deterministic normalization + business rules → canonical MTO.
        result, warnings = normalise_extraction(outcome.raw)

        logger.info(
            "Extraction complete (mode=%s, items=%d, warnings=%d)",
            outcome.mode.value,
            len(result.items),
            len(warnings) + len(outcome.warnings),
        )
        return ExtractResponse(
            status=ProcessingStatus.COMPLETED,
            mode=outcome.mode,
            file=processed.metadata,
            result=result,
            warnings=[*outcome.warnings, *warnings],
        )
