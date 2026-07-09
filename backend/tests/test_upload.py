"""Tests for the upload & preprocessing subsystem.

Coverage (per milestone requirements):
  * valid PNG / JPG / PDF          → produce a normalized image
  * corrupted PDF / image          → FileProcessingError (422)
  * oversized upload               → ValidationError (400)
  * unsupported / unrecognised     → ValidationError (400)
  * cleanup after success & failure
  * end-to-end route behaviour
  * health + Swagger still work
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config.constants import API_V1_PREFIX, TEMP_UPLOAD_DIRNAME
from app.config.settings import Settings
from app.core.exceptions import FileProcessingError, ValidationError
from app.main import create_app
from app.services.upload import (
    ImagePreprocessor,
    TempStorage,
    UploadPipeline,
    UploadValidator,
)

client = TestClient(create_app())


def _pipeline(settings: Settings | None = None) -> UploadPipeline:
    settings = settings or Settings()
    return UploadPipeline(
        settings=settings,
        validator=UploadValidator(settings),
        storage=TempStorage(),
        preprocessor=ImagePreprocessor(settings),
    )


# --- Happy paths: each format normalises to an RGB image -------------------


@pytest.mark.parametrize("fixture_name", ["png_bytes", "jpg_bytes", "pdf_bytes"])
def test_supported_formats_produce_rgb_image(fixture_name: str, request: pytest.FixtureRequest) -> None:
    data: bytes = request.getfixturevalue(fixture_name)
    processed = _pipeline().run(filename=f"drawing.{fixture_name[:3]}", declared_type=None, data=data)

    assert processed.image.mode == "RGB"
    assert processed.metadata.image_width >= 1
    assert processed.metadata.page_count >= 1
    # The abstraction yields bytes without exposing the original format.
    assert processed.to_png_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_large_image_is_downscaled(large_png_bytes: bytes) -> None:
    settings = Settings()
    processed = _pipeline(settings).run(filename="big.png", declared_type=None, data=large_png_bytes)
    assert max(processed.image.width, processed.image.height) == settings.max_image_dimension_px


# --- Corrupt inputs → FileProcessingError ----------------------------------


def test_corrupt_pdf_raises_file_processing_error(corrupt_pdf_bytes: bytes) -> None:
    with pytest.raises(FileProcessingError):
        _pipeline().run(filename="broken.pdf", declared_type=None, data=corrupt_pdf_bytes)


def test_corrupt_image_raises_file_processing_error(corrupt_image_bytes: bytes) -> None:
    with pytest.raises(FileProcessingError):
        _pipeline().run(filename="broken.png", declared_type=None, data=corrupt_image_bytes)


# --- Validation failures → ValidationError ---------------------------------


def test_empty_upload_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _pipeline().run(filename="empty.png", declared_type=None, data=b"")


def test_unsupported_type_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _pipeline().run(filename="notes.txt", declared_type="text/plain", data=b"hello world")


def test_oversized_upload_is_rejected(png_bytes: bytes) -> None:
    # Force a tiny limit so a modest upload counts as oversized.
    settings = Settings(MAX_UPLOAD_SIZE_MB=1)
    assert settings.max_upload_size_bytes == 1 * 1024 * 1024
    validator = UploadValidator(settings)
    big = png_bytes + b"\x00" * (2 * 1024 * 1024)  # > 1 MB
    with pytest.raises(ValidationError):
        validator.validate(filename="big.png", declared_type=None, data=big)


# --- Temp storage cleanup --------------------------------------------------


def test_temp_file_cleaned_after_success() -> None:
    storage = TempStorage()
    captured: Path | None = None
    with storage.staged_file(b"data", suffix=".bin") as path:
        captured = path
        assert path.exists()
    assert captured is not None and not captured.exists()


def test_temp_file_cleaned_after_failure() -> None:
    storage = TempStorage()
    captured: Path | None = None
    with pytest.raises(RuntimeError):  # noqa: SIM117 (inner context must raise inside pytest.raises)
        with storage.staged_file(b"data", suffix=".bin") as path:
            captured = path
            assert path.exists()
            raise RuntimeError("boom")
    assert captured is not None and not captured.exists()


def test_temp_files_have_unique_names() -> None:
    base = Path(tempfile.gettempdir()) / TEMP_UPLOAD_DIRNAME
    storage = TempStorage()
    with storage.staged_file(b"a") as p1, storage.staged_file(b"b") as p2:
        assert p1 != p2
        assert p1.parent == base


# --- Route-level end-to-end ------------------------------------------------


def test_extract_endpoint_accepts_png(png_bytes: bytes) -> None:
    response = client.post(
        f"{API_V1_PREFIX}/extract",
        files={"file": ("drawing.png", png_bytes, "image/png")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["mode"] == "mock"  # no API key configured in tests
    # AI extraction now populates the result (mock provider).
    assert body["result"] is not None
    assert body["result"]["summary"]["total_items"] >= 1
    assert body["file"]["content_type"] == "image/png"
    assert body["file"]["image_width"] >= 1


def test_extract_endpoint_rejects_unsupported_type() -> None:
    response = client.post(
        f"{API_V1_PREFIX}/extract",
        files={"file": ("notes.txt", b"just text", "text/plain")},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "validation_error"
    # No internal detail / stack trace leaked.
    assert "message" in body


def test_extract_endpoint_rejects_corrupt_pdf(corrupt_pdf_bytes: bytes) -> None:
    response = client.post(
        f"{API_V1_PREFIX}/extract",
        files={"file": ("broken.pdf", corrupt_pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "file_processing_error"


# --- Regression: existing endpoints still work -----------------------------


def test_health_still_ok() -> None:
    assert client.get(f"{API_V1_PREFIX}/health").status_code == 200


def test_openapi_documents_extract() -> None:
    schema = client.get("/openapi.json").json()
    assert f"{API_V1_PREFIX}/extract" in schema["paths"]
