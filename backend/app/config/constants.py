"""Application-wide constants that do not depend on the environment.

Anything configurable per-deployment belongs in ``settings.py`` (env-driven).
Anything that is a fixed property of the application belongs here.
"""

from __future__ import annotations

from typing import Final

# API routing
API_V1_PREFIX: Final[str] = "/api/v1"

# Human-readable application metadata (surfaced in Swagger).
APP_NAME: Final[str] = "Isometric MTO Generator API"
APP_VERSION: Final[str] = "0.1.0"
APP_DESCRIPTION: Final[str] = (
    "Converts piping isometric drawings into a structured Material Take-Off (MTO)."
)

# Bytes-per-megabyte, named to avoid the magic number ``1024 * 1024`` in code.
BYTES_PER_MEGABYTE: Final[int] = 1024 * 1024

# ---------------------------------------------------------------------------
# Upload / file-type constants
# ---------------------------------------------------------------------------
# Allowed file extensions (lower-case, with dot). Extension is a *secondary*
# check — MIME type and magic bytes are the primary gates.
ALLOWED_EXTENSIONS: Final[frozenset[str]] = frozenset({".png", ".jpg", ".jpeg", ".pdf"})

# Magic-byte signatures used to verify a file's *actual* type, independent of
# its declared MIME/extension (both of which the client controls). We only need
# enough leading bytes to disambiguate the formats we accept.
PNG_SIGNATURE: Final[bytes] = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE: Final[bytes] = b"\xff\xd8\xff"
PDF_SIGNATURE: Final[bytes] = b"%PDF-"

# Sub-directory (under the OS temp dir) where uploads are briefly staged.
TEMP_UPLOAD_DIRNAME: Final[str] = "isometric_mto_uploads"

# Canonical intermediate image format handed to the AI layer.
NORMALIZED_IMAGE_FORMAT: Final[str] = "PNG"
NORMALIZED_IMAGE_MODE: Final[str] = "RGB"
