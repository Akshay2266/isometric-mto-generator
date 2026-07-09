"""Upload pipeline orchestrator.

Owns the *order* of the ingest stages and the cross-cutting concerns around them
(timing, logging, and — via the storage context manager — cleanup). The API
route delegates here and stays free of business logic.

The pipeline works in memory. It still stages the upload to a temp file inside a
context manager to satisfy the "temporary storage with guaranteed cleanup"
requirement and to give future tools that need a real path a safe one — but the
staged file's lifetime is strictly bounded by this method.
"""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from pathlib import PurePath

from app.config.settings import Settings
from app.models.upload import FileMetadata
from app.services.upload.preprocessing import ImagePreprocessor
from app.services.upload.processed_image import ProcessedImage
from app.services.upload.storage import TempStorage
from app.services.upload.validation import UploadValidator

logger = logging.getLogger(__name__)

_EXTENSION_BY_MIME = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "application/pdf": ".pdf",
}


class UploadPipeline:
    """Coordinates validation, staging, and preprocessing of one upload."""

    def __init__(
        self,
        settings: Settings,
        validator: UploadValidator,
        storage: TempStorage,
        preprocessor: ImagePreprocessor,
    ) -> None:
        self._settings = settings
        self._validator = validator
        self._storage = storage
        self._preprocessor = preprocessor

    def run(self, *, filename: str | None, declared_type: str | None, data: bytes) -> ProcessedImage:
        """Execute the full ingest pipeline for a single upload.

        Returns a :class:`ProcessedImage` ready for the (future) AI layer.
        Raises :class:`~app.core.exceptions.ValidationError` or
        :class:`~app.core.exceptions.FileProcessingError` on failure — both of
        which the global handler turns into structured responses.
        """
        uploaded_at = datetime.now(UTC)
        started = time.perf_counter()
        logger.info("Upload received (filename=%r, declared_type=%r)", filename, declared_type)

        # 1. Validate (never trust the client). Returns the *verified* MIME type.
        verified_type = self._validator.validate(
            filename=filename, declared_type=declared_type, data=data
        )

        # 2. Stage to a temp file with guaranteed cleanup, then preprocess.
        suffix = _EXTENSION_BY_MIME.get(verified_type, "")
        with self._storage.staged_file(data, suffix=suffix):
            image, page_count = self._preprocessor.process(data=data, content_type=verified_type)

        elapsed_ms = (time.perf_counter() - started) * 1000.0
        metadata = FileMetadata(
            original_filename=self._safe_filename(filename),
            content_type=verified_type,
            size_bytes=len(data),
            image_width=image.width,
            image_height=image.height,
            page_count=page_count,
            uploaded_at=uploaded_at,
            processing_ms=round(elapsed_ms, 2),
        )
        logger.info("Preprocessing complete in %.2f ms", elapsed_ms)
        return ProcessedImage(image=image, metadata=metadata)

    @staticmethod
    def _safe_filename(filename: str | None) -> str:
        """Reduce a client filename to a safe basename for display/metadata."""
        if not filename:
            return "upload"
        # Strip any directory components a client may have injected.
        return PurePath(filename).name or "upload"
