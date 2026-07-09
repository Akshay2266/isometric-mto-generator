"""CSV export service.

Serialises a validated :class:`~app.models.mto.MTOResult` into CSV text. It
depends **only** on the canonical domain model — never on the AI layer, the
upload layer, or FastAPI.

Why this separation matters:
  * The same ``MTOResult`` drives both the on-screen table and this CSV, so the
    two can never disagree (single source of truth).
  * The service is trivially unit-testable with a hand-built model — no provider,
    no network, no file I/O.
  * Whether the result came from Gemini or the mock provider is irrelevant here;
    both produce byte-identical CSV, because both are normalised to the same
    domain model upstream.

Excel compatibility: output is UTF-8 with a BOM (``utf-8-sig``) so Excel detects
the encoding and renders accented / degree characters correctly; line endings
are CRLF per the CSV spec (RFC 4180), which ``csv.writer`` produces by default.
"""

from __future__ import annotations

import csv
import io
import logging

from app.core.exceptions import CsvGenerationError
from app.models.mto import MTOItem, MTOResult

logger = logging.getLogger(__name__)

# Column order and human-readable headers for the export. Defined once so the
# header row and the per-item row builder can never drift apart.
_COLUMNS: tuple[str, ...] = (
    "Item Number",
    "Category",
    "Description",
    "Size (NPS)",
    "Schedule / Rating",
    "Material Specification",
    "End Type",
    "Quantity",
    "Unit",
    "Length (m)",
    "Confidence",
    "Remarks",
)


class CsvExportService:
    """Converts an MTO result into CSV text."""

    def generate(self, result: MTOResult) -> str:
        """Serialise ``result`` to a CSV string (UTF-8 BOM, CRLF rows).

        Raises:
            CsvGenerationError: if serialisation fails for any reason. The error
                is structured and safe to surface; the stack trace is logged
                server-side only.
        """
        logger.info("CSV generation started (%d row(s))", len(result.items))
        try:
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow(_COLUMNS)
            for item in result.items:
                writer.writerow(self._row(item))
            # Prepend a BOM so Excel opens the UTF-8 file with correct encoding.
            csv_text = "﻿" + buffer.getvalue()
        except Exception as exc:  # defensive: never leak an unexpected error
            logger.exception("CSV generation failed: %s", exc)
            raise CsvGenerationError("Failed to generate the CSV export.") from exc

        logger.info("CSV generation completed (%d bytes)", len(csv_text.encode("utf-8")))
        return csv_text

    @staticmethod
    def build_filename(result: MTOResult) -> str:
        """Derive a safe, descriptive download filename from the drawing number."""
        drawing = result.metadata.drawing_number
        if not drawing:
            return "mto_export.csv"
        # Keep only filename-safe characters; collapse everything else to '_'.
        safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in drawing).strip("_")
        return f"mto_{safe}.csv" if safe else "mto_export.csv"

    # -- row rendering ------------------------------------------------------

    @staticmethod
    def _row(item: MTOItem) -> list[str]:
        """Render one MTO item as a list of stringified cell values.

        ``None`` becomes an empty cell; enums render as their string value; the
        ``csv`` module handles quoting/escaping of commas, quotes, and newlines.
        """
        return [
            str(item.item_number),
            item.category.value,
            item.description,
            _cell(item.pipe_size),
            _cell(item.schedule),
            _cell(item.material),
            item.end_type.value if item.end_type else "",
            _number(item.quantity),
            item.unit.value,
            _number(item.length_m),
            f"{item.confidence:.2f}",
            _cell(item.remarks),
        ]


def _cell(value: str | None) -> str:
    """Render an optional string cell (``None`` → empty)."""
    return value if value is not None else ""


def _number(value: float | None) -> str:
    """Render a numeric cell, trimming trailing ``.0`` for whole numbers."""
    if value is None:
        return ""
    if value == int(value):
        return str(int(value))
    return str(value)
