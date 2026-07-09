"""CSV export route.

Stateless by design: the client posts back the ``MTOResult`` it received from
``/extract`` and receives a CSV file download. This keeps the backend free of a
persistence layer while preserving a single source of truth — the CSV is
generated server-side from the same validated domain model that produced the
on-screen table.

The route stays thin: it delegates serialization to :class:`CsvExportService`
and only assembles the streaming HTTP download response (correct MIME type,
filename, and ``Content-Disposition`` for browser download).
"""

from __future__ import annotations

import io
import logging

from fastapi import APIRouter, status
from fastapi.responses import StreamingResponse

from app.api.dependencies import CsvServiceDep
from app.models.common import ErrorResponse
from app.models.export import CsvExportRequest

logger = logging.getLogger(__name__)

router = APIRouter(tags=["export"])

_CSV_MEDIA_TYPE = "text/csv; charset=utf-8"


@router.post(
    "/export/csv",
    summary="Export a Material Take-Off as a downloadable CSV file",
    description=(
        "Accepts a validated MTO result (typically the `result` returned by "
        "`/extract`) and streams back a UTF-8 CSV file for download. The response "
        "is a file attachment, not JSON."
    ),
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "CSV file download.",
            "content": {"text/csv": {"schema": {"type": "string", "format": "binary"}}},
        },
        422: {
            "model": ErrorResponse,
            "description": "The posted MTO failed validation.",
        },
        500: {
            "model": ErrorResponse,
            "description": "CSV generation failed unexpectedly.",
        },
    },
    status_code=status.HTTP_200_OK,
)
async def export_csv(payload: CsvExportRequest, csv_service: CsvServiceDep) -> StreamingResponse:
    """Serialise the posted MTO to CSV and return it as a file download."""
    logger.info("CSV download requested")
    csv_text = csv_service.generate(payload.result)
    filename = csv_service.build_filename(payload.result)

    # Stream from an in-memory buffer. Encoding to UTF-8 preserves the BOM the
    # service prepended, so Excel opens the file with correct encoding.
    buffer = io.BytesIO(csv_text.encode("utf-8"))
    logger.info("CSV download completed (filename=%s)", filename)
    return StreamingResponse(
        buffer,
        media_type=_CSV_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
