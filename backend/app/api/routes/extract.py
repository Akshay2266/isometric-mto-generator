"""Extract route — upload + preprocessing entry point.

Deliberately thin: it parses the multipart upload, hands the bytes to the
injected :class:`UploadPipeline`, and maps the result onto the response model.
All validation and processing happen in services; domain errors raised there are
turned into structured responses by the global exception handlers.

For this milestone the endpoint performs upload + preprocessing only, so
``result`` is always ``None``. The contract is intentionally forward-compatible:
AI extraction will populate ``result`` without changing anything a current client
depends on.
"""

from __future__ import annotations

from fastapi import APIRouter, File, UploadFile, status

from app.api.dependencies import ExtractionPipelineDep
from app.models.upload import ExtractResponse

router = APIRouter(tags=["extract"])


@router.post(
    "/extract",
    response_model=ExtractResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload a drawing and extract its Material Take-Off",
    description=(
        "Accepts exactly one PNG, JPG, or PDF (multipart/form-data), validates "
        "and normalises it, then extracts a structured MTO using the configured "
        "AI provider. With no API key (or FORCE_MOCK set) the response is served "
        "by the mock provider and reports `mode: mock`."
    ),
)
async def extract(
    pipeline: ExtractionPipelineDep,
    file: UploadFile = File(..., description="The isometric drawing (PNG, JPG, or PDF)."),
) -> ExtractResponse:
    """Handle a single drawing upload and return its extracted MTO."""
    data = await file.read()
    return pipeline.run(
        filename=file.filename,
        declared_type=file.content_type,
        data=data,
    )
