"""Tests for the CSV export service and endpoint.

Coverage (per milestone requirements):
  * CSV generation, correct headers, filename, MIME type
  * Large MTO, empty MTO, special characters, Unicode
  * Download endpoint behaviour and headers
  * Validation-error path (malformed MTO body)
  * Mock-provider compatibility (end-to-end extract → export)
"""

from __future__ import annotations

import csv
import io

from fastapi.testclient import TestClient

from app.config.constants import API_V1_PREFIX
from app.main import create_app
from app.models.enums import EndType, MaterialCategory, Unit
from app.models.mto import DrawingMetadata, MTOItem, MTOResult, Summary
from app.services.csv import CsvExportService

client = TestClient(create_app())

_EXPECTED_HEADERS = [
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
]


def _result(items: list[MTOItem], drawing_number: str | None = "ISO-1001-A") -> MTOResult:
    return MTOResult(
        metadata=DrawingMetadata(drawing_number=drawing_number),
        items=items,
        summary=Summary.from_items(items),
    )


def _parse(csv_text: str) -> list[list[str]]:
    """Parse CSV text (stripping the BOM) into rows."""
    return list(csv.reader(io.StringIO(csv_text.lstrip("﻿"))))


# --- Service: structure -----------------------------------------------------


def test_csv_has_expected_headers() -> None:
    item = MTOItem(item_number=1, category=MaterialCategory.PIPE, description="Pipe", quantity=1, unit=Unit.M)
    rows = _parse(CsvExportService().generate(_result([item])))
    assert rows[0] == _EXPECTED_HEADERS


def test_csv_starts_with_utf8_bom() -> None:
    item = MTOItem(item_number=1, category=MaterialCategory.PIPE, description="Pipe", quantity=1, unit=Unit.M)
    text = CsvExportService().generate(_result([item]))
    assert text.startswith("﻿")  # Excel-friendly UTF-8 BOM


def test_csv_row_renders_all_fields() -> None:
    item = MTOItem(
        item_number=1,
        category=MaterialCategory.FLANGE,
        description="WN Flange",
        pipe_size='6"',
        schedule="SCH 40",
        material="ASTM A105",
        end_type=EndType.FLGD,
        quantity=2,
        unit=Unit.EA,
        confidence=0.88,
        remarks="note",
    )
    rows = _parse(CsvExportService().generate(_result([item])))
    row = rows[1]
    assert row == ["1", "Flange", "WN Flange", '6"', "SCH 40", "ASTM A105", "FLGD", "2", "EA", "", "0.88", "note"]


def test_empty_mto_produces_header_only() -> None:
    rows = _parse(CsvExportService().generate(_result([])))
    assert len(rows) == 1
    assert rows[0] == _EXPECTED_HEADERS


def test_large_mto_produces_all_rows() -> None:
    items = [
        MTOItem(item_number=i, category=MaterialCategory.FITTING, description=f"Fitting {i}", quantity=1, unit=Unit.EA)
        for i in range(1, 501)
    ]
    rows = _parse(CsvExportService().generate(_result(items)))
    assert len(rows) == 501  # header + 500 data rows


# --- Service: escaping / encoding -------------------------------------------


def test_special_characters_are_escaped() -> None:
    item = MTOItem(
        item_number=1,
        category=MaterialCategory.VALVE,
        description='Valve, "gate", 6"',  # comma and embedded quotes
        quantity=1,
        unit=Unit.EA,
        remarks="line1\nline2",  # embedded newline
    )
    text = CsvExportService().generate(_result([item]))
    # csv.reader must round-trip the tricky values back intact.
    rows = _parse(text)
    assert rows[1][2] == 'Valve, "gate", 6"'
    assert rows[1][11] == "line1\nline2"


def test_unicode_is_preserved() -> None:
    item = MTOItem(
        item_number=1,
        category=MaterialCategory.FITTING,
        description="90° Elbow",  # degree sign
        quantity=1,
        unit=Unit.EA,
    )
    text = CsvExportService().generate(_result([item]))
    assert "90° Elbow" in text
    # Survives a UTF-8 encode/decode round-trip (what the HTTP layer does).
    assert "90° Elbow" in text.encode("utf-8").decode("utf-8")


# --- Service: filename ------------------------------------------------------


def test_filename_from_drawing_number() -> None:
    assert CsvExportService().build_filename(_result([], "ISO-1001-A")) == "mto_ISO-1001-A.csv"


def test_filename_sanitises_unsafe_characters() -> None:
    name = CsvExportService().build_filename(_result([], '6"-P/1503'))
    assert name.startswith("mto_")
    assert name.endswith(".csv")
    assert '"' not in name and "/" not in name


def test_filename_falls_back_without_drawing_number() -> None:
    assert CsvExportService().build_filename(_result([], None)) == "mto_export.csv"


# --- Endpoint ---------------------------------------------------------------


def _extract_mock() -> dict:
    """Run the real extract endpoint in mock mode and return the JSON body."""
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (200, 150), (250, 250, 250)).save(buf, format="PNG")
    resp = client.post(
        f"{API_V1_PREFIX}/extract",
        files={"file": ("drawing.png", buf.getvalue(), "image/png")},
    )
    assert resp.status_code == 200
    return resp.json()


def test_export_endpoint_returns_csv_download() -> None:
    body = _extract_mock()
    resp = client.post(f"{API_V1_PREFIX}/export/csv", json={"result": body["result"]})

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    assert "attachment" in resp.headers["content-disposition"]
    assert ".csv" in resp.headers["content-disposition"]

    rows = _parse(resp.text)
    assert rows[0] == _EXPECTED_HEADERS
    assert len(rows) >= 2  # header + at least one item from the mock sample


def test_export_endpoint_rejects_malformed_mto() -> None:
    # Missing required fields inside the result → structured 422, not a crash.
    resp = client.post(f"{API_V1_PREFIX}/export/csv", json={"result": {"items": [{"bad": True}]}})
    assert resp.status_code == 422
    body = resp.json()
    # Our uniform validation-error envelope, not FastAPI's default shape.
    assert body["code"] == "validation_error"
    assert isinstance(body["errors"], list)


def test_export_endpoint_rejects_missing_body() -> None:
    resp = client.post(f"{API_V1_PREFIX}/export/csv", json={})
    assert resp.status_code == 422
