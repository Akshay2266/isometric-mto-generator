"""Request model for the stateless CSV export endpoint.

Because the backend is stateless (no database, no job store), a client exports
CSV by posting back the ``MTOResult`` it received from ``/extract``. Wrapping it
in a request model gives the endpoint a documented, Pydantic-validated body — a
malformed or empty MTO is rejected with a structured error before the CSV
service ever runs.

When a persistence layer is introduced later, a companion
``GET /mto/{job_id}/csv`` can be added without changing this one.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.mto import MTOResult


class CsvExportRequest(BaseModel):
    """Body for ``POST /api/v1/export/csv`` — the MTO to serialise."""

    result: MTOResult = Field(description="A validated MTO result to export as CSV.")
