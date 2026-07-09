"""Server-side upload validation.

Everything here answers one question: *is this upload something we are willing
to try to process?* It runs before any decoding and never trusts client-supplied
metadata — the declared MIME type and filename are treated as hints, while the
authoritative check is the file's magic-byte signature.

Raising :class:`ValidationError` (HTTP 400) keeps rejection reasons consistent
and safe to show to the user.
"""

from __future__ import annotations

import logging
from pathlib import PurePath

from app.config.constants import (
    ALLOWED_EXTENSIONS,
    JPEG_SIGNATURE,
    PDF_SIGNATURE,
    PNG_SIGNATURE,
)
from app.config.settings import Settings
from app.core.exceptions import ValidationError

logger = logging.getLogger(__name__)

# Map each accepted magic-byte signature to the canonical MIME type it implies.
_SIGNATURE_TO_MIME: tuple[tuple[bytes, str], ...] = (
    (PNG_SIGNATURE, "image/png"),
    (JPEG_SIGNATURE, "image/jpeg"),
    (PDF_SIGNATURE, "application/pdf"),
)


class UploadValidator:
    """Validates raw upload bytes against the configured policy.

    Constructed with :class:`Settings` so size and allowed-type limits are
    injected, not hard-coded — this makes the validator reusable and easy to
    unit-test with different policies.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def validate(self, *, filename: str | None, declared_type: str | None, data: bytes) -> str:
        """Validate an upload and return its *verified* MIME type.

        Args:
            filename: Client-supplied filename (may be ``None``).
            declared_type: Client-supplied content type (may be ``None``).
            data: The full file contents.

        Returns:
            The MIME type proven by the file's magic bytes.

        Raises:
            ValidationError: If the upload is empty, too large, has an
                unsupported extension, or its real type is not allowed.
        """
        self._reject_empty(data)
        self._reject_oversized(data)
        self._reject_bad_extension(filename)
        verified_type = self._detect_and_verify_type(data)

        logger.info(
            "Validation passed (declared=%s, verified=%s, size=%d bytes)",
            declared_type,
            verified_type,
            len(data),
        )
        return verified_type

    # -- individual rules ---------------------------------------------------

    def _reject_empty(self, data: bytes) -> None:
        if not data:
            logger.warning("Validation failed: empty upload")
            raise ValidationError("The uploaded file is empty.")

    def _reject_oversized(self, data: bytes) -> None:
        limit = self._settings.max_upload_size_bytes
        if len(data) > limit:
            logger.warning("Validation failed: %d bytes exceeds limit %d", len(data), limit)
            raise ValidationError(
                f"File exceeds the maximum size of {self._settings.max_upload_size_mb} MB."
            )

    def _reject_bad_extension(self, filename: str | None) -> None:
        # Extension is a secondary, cheap sanity check; magic bytes are decisive.
        if not filename:
            return
        suffix = PurePath(filename).suffix.lower()
        if suffix and suffix not in ALLOWED_EXTENSIONS:
            logger.warning("Validation failed: unsupported extension %r", suffix)
            raise ValidationError(
                "Unsupported file type. Please upload a PNG, JPG, or PDF."
            )

    def _detect_and_verify_type(self, data: bytes) -> str:
        """Determine the true MIME type from magic bytes and confirm it's allowed."""
        detected = next(
            (mime for signature, mime in _SIGNATURE_TO_MIME if data.startswith(signature)),
            None,
        )
        if detected is None:
            logger.warning("Validation failed: unrecognised file signature")
            raise ValidationError(
                "The file could not be recognised as a PNG, JPG, or PDF."
            )
        if detected not in self._settings.allowed_file_types:
            logger.warning("Validation failed: %s not in allowed types", detected)
            raise ValidationError("Unsupported file type. Please upload a PNG, JPG, or PDF.")
        return detected
