"""FastAPI dependency providers.

Central place that assembles services from configuration and injects them into
routes. Keeping construction here (rather than inside routes) means:

  * routes stay thin and declarative;
  * services receive their dependencies explicitly (testable in isolation);
  * swapping an implementation later touches one wiring function, not N routes.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.config.settings import Settings, get_settings
from app.pipeline.extraction_pipeline import ExtractionPipeline
from app.services.csv import CsvExportService
from app.services.extractors import build_extractor
from app.services.upload import (
    ImagePreprocessor,
    TempStorage,
    UploadPipeline,
    UploadValidator,
)

# Reusable typed alias for the settings dependency.
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_upload_pipeline(settings: SettingsDep) -> UploadPipeline:
    """Construct the upload pipeline with its collaborators wired in."""
    return UploadPipeline(
        settings=settings,
        validator=UploadValidator(settings),
        storage=TempStorage(),
        preprocessor=ImagePreprocessor(settings),
    )


UploadPipelineDep = Annotated[UploadPipeline, Depends(get_upload_pipeline)]


def get_extraction_pipeline(
    settings: SettingsDep, upload_pipeline: UploadPipelineDep
) -> ExtractionPipeline:
    """Construct the full extraction pipeline (upload + AI + normalize).

    The extractor is chosen by the factory from configuration, so this route
    wiring contains no provider-selection logic of its own.
    """
    return ExtractionPipeline(
        upload_pipeline=upload_pipeline,
        extractor=build_extractor(settings),
    )


ExtractionPipelineDep = Annotated[ExtractionPipeline, Depends(get_extraction_pipeline)]


def get_csv_service() -> CsvExportService:
    """Provide the CSV export service.

    Stateless and dependency-free, so a fresh instance per request is cheap and
    keeps the service trivially swappable/mocked in tests.
    """
    return CsvExportService()


CsvServiceDep = Annotated[CsvExportService, Depends(get_csv_service)]
