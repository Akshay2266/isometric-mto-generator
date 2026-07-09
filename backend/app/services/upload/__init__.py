"""Upload & preprocessing subsystem.

Transforms any supported upload (PNG/JPG/PDF) into a single normalized
:class:`ProcessedImage`, independent of any AI concern.
"""

from __future__ import annotations

from app.services.upload.pipeline import UploadPipeline
from app.services.upload.preprocessing import ImagePreprocessor
from app.services.upload.processed_image import ProcessedImage
from app.services.upload.storage import TempStorage
from app.services.upload.validation import UploadValidator

__all__ = [
    "UploadPipeline",
    "ImagePreprocessor",
    "ProcessedImage",
    "TempStorage",
    "UploadValidator",
]
