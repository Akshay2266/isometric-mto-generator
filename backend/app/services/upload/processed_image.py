"""The single abstraction the rest of the application consumes.

``ProcessedImage`` is what the preprocessing pipeline produces and what the AI
layer (a later milestone) will accept. It exposes a normalized in-memory image
and a way to obtain canonical bytes — deliberately hiding whether the original
upload was a PDF or a raster image.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from PIL import Image

from app.config.constants import NORMALIZED_IMAGE_FORMAT
from app.models.upload import FileMetadata


@dataclass(frozen=True)
class ProcessedImage:
    """A normalized drawing ready for AI processing.

    Attributes:
        image: An RGB :class:`PIL.Image.Image`, orientation-corrected and
            size-normalized.
        metadata: Descriptive metadata about the source and the result.
    """

    image: Image.Image
    metadata: FileMetadata

    def to_png_bytes(self) -> bytes:
        """Serialise the normalized image to PNG bytes.

        This is the seam an AI provider consumes: it asks for bytes and never
        needs to know the upload's original format. PNG is lossless, so no
        engineering-drawing detail is degraded.
        """
        buffer = BytesIO()
        self.image.save(buffer, format=NORMALIZED_IMAGE_FORMAT)
        return buffer.getvalue()
