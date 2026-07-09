"""Preprocessing: turn any supported upload into one normalized image.

This module owns the *only* place in the codebase that branches on
"PDF vs. image". Everything downstream receives a :class:`ProcessedImage` and is
oblivious to the original format.

Normalisation is intentionally conservative — this is *not* enhancement:
  * apply EXIF orientation so rotated photos of drawings sit upright;
  * convert to RGB so colour mode is predictable;
  * downscale (never upscale) to a bounded longest edge, preserving aspect
    ratio, so payloads stay reasonable without degrading legibility.
"""

from __future__ import annotations

import logging
from io import BytesIO

import fitz  # PyMuPDF
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config.constants import NORMALIZED_IMAGE_MODE
from app.config.settings import Settings
from app.core.exceptions import FileProcessingError

logger = logging.getLogger(__name__)

# Render PDF pages at 2x the default 72 DPI (→144 DPI) so thin drawing lines and
# small annotations survive rasterisation before any downscaling.
_PDF_RENDER_ZOOM = 2.0

# Pillow refuses to open images above this pixel count (decompression-bomb
# guard). Engineering drawings are well under this; we set it explicitly rather
# than relying on the library default.
Image.MAX_IMAGE_PIXELS = 64_000_000


class ImagePreprocessor:
    """Converts and normalises uploads into :class:`ProcessedImage` objects."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def process(self, *, data: bytes, content_type: str) -> tuple[Image.Image, int]:
        """Decode ``data`` into a normalized RGB image.

        Args:
            data: Verified upload bytes.
            content_type: The MIME type proven during validation.

        Returns:
            A tuple of ``(normalized_image, page_count)``.

        Raises:
            FileProcessingError: If the file cannot be decoded/rendered.
        """
        if content_type == "application/pdf":
            image, page_count = self._render_pdf_first_page(data)
        else:
            image, page_count = self._load_raster_image(data), 1

        normalized = self._normalize(image)
        logger.info(
            "Image normalized (%dx%d, %d page(s))",
            normalized.width,
            normalized.height,
            page_count,
        )
        return normalized, page_count

    # -- format-specific loading -------------------------------------------

    def _render_pdf_first_page(self, data: bytes) -> tuple[Image.Image, int]:
        """Rasterise the first page of a PDF into a PIL image."""
        try:
            with fitz.open(stream=data, filetype="pdf") as document:
                if document.page_count < 1:
                    raise FileProcessingError("The PDF contains no pages.")

                page = document.load_page(0)
                matrix = fitz.Matrix(_PDF_RENDER_ZOOM, _PDF_RENDER_ZOOM)
                pixmap = page.get_pixmap(matrix=matrix)
                image = Image.open(BytesIO(pixmap.tobytes("png")))
                image.load()  # force decode now so errors surface here
                logger.info("PDF converted (page 1 of %d)", document.page_count)
                return image, document.page_count
        except FileProcessingError:
            raise
        except Exception as exc:  # corrupt/encrypted/unreadable PDF
            logger.warning("PDF rendering failed: %s", exc)
            raise FileProcessingError("The PDF could not be read. It may be corrupted.") from exc

    def _load_raster_image(self, data: bytes) -> Image.Image:
        """Safely load a PNG/JPG into a PIL image."""
        try:
            image = Image.open(BytesIO(data))
            image.load()  # force decode now so truncated files fail here
            return image
        except (UnidentifiedImageError, OSError) as exc:  # corrupt/truncated image
            logger.warning("Image decoding failed: %s", exc)
            raise FileProcessingError("The image could not be read. It may be corrupted.") from exc

    # -- normalisation ------------------------------------------------------

    def _normalize(self, image: Image.Image) -> Image.Image:
        """Apply orientation, colour-mode, and size normalisation."""
        # 1. Honour EXIF orientation (photos of drawings taken on a phone).
        image = ImageOps.exif_transpose(image)

        # 2. Predictable colour mode.
        if image.mode != NORMALIZED_IMAGE_MODE:
            image = image.convert(NORMALIZED_IMAGE_MODE)

        # 3. Downscale only — never upscale, always preserve aspect ratio.
        image = self._downscale_if_needed(image)
        return image

    def _downscale_if_needed(self, image: Image.Image) -> Image.Image:
        limit = self._settings.max_image_dimension_px
        longest_edge = max(image.width, image.height)
        if longest_edge <= limit:
            return image

        scale = limit / longest_edge
        new_size = (round(image.width * scale), round(image.height * scale))
        # LANCZOS preserves line sharpness better than cheaper filters.
        resized = image.resize(new_size, Image.Resampling.LANCZOS)
        logger.info(
            "Image downscaled from %dx%d to %dx%d",
            image.width,
            image.height,
            resized.width,
            resized.height,
        )
        return resized
