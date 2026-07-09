"""Tests for the AI extraction subsystem.

Coverage (per milestone requirements):
  * Mock provider produces a valid extraction
  * Provider factory selects mock vs. gemini correctly
  * Normalization: enum mapping, defaults, derived gaskets/bolts, summary
  * Malformed / empty AI responses raise ExtractionError
  * Missing API key → mock; resilient fallback on provider failure
  * "Successful Gemini parsing" via a fake SDK client (no network)
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from PIL import Image

from app.config.settings import Settings
from app.core.exceptions import ExtractionError
from app.models.enums import MaterialCategory, ResponseMode, Unit
from app.models.extraction import RawExtraction, RawItem, RawMetadata
from app.models.upload import FileMetadata
from app.pipeline.stages.normalize import normalise_extraction
from app.services.extractors import (
    ExtractionOutcome,
    MockExtractor,
    ResilientExtractor,
    build_extractor,
)
from app.services.extractors.base import MTOExtractor
from app.services.upload.processed_image import ProcessedImage


def _processed_image() -> ProcessedImage:
    """A minimal ProcessedImage for feeding extractors."""
    image = Image.new("RGB", (64, 48), (255, 255, 255))
    meta = FileMetadata(
        original_filename="drawing.png",
        content_type="image/png",
        size_bytes=100,
        image_width=64,
        image_height=48,
        page_count=1,
        uploaded_at=datetime.now(UTC),
        processing_ms=1.0,
    )
    return ProcessedImage(image=image, metadata=meta)


# --- Mock provider ----------------------------------------------------------


def test_mock_extractor_returns_sample() -> None:
    outcome = MockExtractor().extract(_processed_image())
    assert outcome.mode is ResponseMode.MOCK
    assert len(outcome.raw.items) >= 1
    assert outcome.raw.metadata.drawing_number == "ISO-1001-A"


def test_mock_extractor_satisfies_protocol() -> None:
    assert isinstance(MockExtractor(), MTOExtractor)


# --- Factory ----------------------------------------------------------------


def test_factory_returns_mock_without_key() -> None:
    extractor = build_extractor(Settings(GEMINI_API_KEY=None))
    assert isinstance(extractor, MockExtractor)


def test_factory_forces_mock_when_flag_set() -> None:
    extractor = build_extractor(Settings(GEMINI_API_KEY="secret", FORCE_MOCK=True))
    assert isinstance(extractor, MockExtractor)


def test_factory_returns_gemini_wrapped_when_key_present() -> None:
    extractor = build_extractor(Settings(GEMINI_API_KEY="secret"))
    # Wrapped in the resilient fallback; advertises the primary's mode.
    assert isinstance(extractor, ResilientExtractor)
    assert extractor.mode is ResponseMode.GEMINI


# --- Normalization ----------------------------------------------------------


def test_normalisation_maps_synonyms_to_enums() -> None:
    raw = RawExtraction(items=[RawItem(category="Elbow", description="90 LR", quantity=2, unit="EA")])
    result, _ = normalise_extraction(raw)
    assert result.items[0].category is MaterialCategory.FITTING


def test_unknown_category_becomes_unknown_not_error() -> None:
    raw = RawExtraction(items=[RawItem(category="Widget", description="?", quantity=1)])
    result, _ = normalise_extraction(raw)
    assert result.items[0].category is MaterialCategory.UNKNOWN


def test_missing_unit_defaults_by_category() -> None:
    raw = RawExtraction(
        items=[
            RawItem(category="Pipe", description="pipe", quantity=3, length_m=3),
            RawItem(category="Valve", description="valve", quantity=1),
        ]
    )
    result, _ = normalise_extraction(raw)
    by_cat = {i.category: i for i in result.items if i.category in (MaterialCategory.PIPE, MaterialCategory.VALVE)}
    assert by_cat[MaterialCategory.PIPE].unit is Unit.M
    assert by_cat[MaterialCategory.VALVE].unit is Unit.EA


def test_flanged_joint_derives_gasket_and_bolt_set() -> None:
    raw = RawExtraction(
        items=[RawItem(category="Flange", description="WN Flange", pipe_size='6"', quantity=2, unit="EA")]
    )
    result, _ = normalise_extraction(raw)
    categories = [i.category for i in result.items]
    assert MaterialCategory.GASKET in categories
    assert MaterialCategory.BOLT in categories
    # Derived quantities match the flange count.
    gasket = next(i for i in result.items if i.category is MaterialCategory.GASKET)
    assert gasket.quantity == 2


def test_summary_is_derived_and_consistent() -> None:
    outcome = MockExtractor().extract(_processed_image())
    result, _ = normalise_extraction(outcome.raw)
    assert result.summary.total_items == len(result.items)
    assert result.summary.total_pipe_length_m > 0
    assert 0.0 <= result.summary.average_confidence <= 1.0


def test_empty_extraction_warns() -> None:
    result, warnings = normalise_extraction(RawExtraction())
    assert result.items == []
    assert any("No materials" in w for w in warnings)


# --- Gemini parsing (fake SDK, no network) ----------------------------------


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


class _FakeModels:
    def __init__(self, text: str, raises: Exception | None = None) -> None:
        self._text = text
        self._raises = raises

    def generate_content(self, **_: object) -> _FakeResponse:
        if self._raises is not None:
            raise self._raises
        return _FakeResponse(self._text)


def _gemini_with_fake(text: str, raises: Exception | None = None):
    """Build a GeminiExtractor whose SDK client is replaced by a fake."""
    from app.services.extractors.gemini import GeminiExtractor

    extractor = GeminiExtractor(Settings(GEMINI_API_KEY="secret"))
    extractor._client = type("C", (), {"models": _FakeModels(text, raises)})()  # type: ignore[attr-defined]
    return extractor


def test_gemini_parses_valid_structured_json() -> None:
    payload = RawExtraction(
        metadata=RawMetadata(drawing_number="D-1"),
        items=[RawItem(category="Pipe", description="pipe", quantity=5, unit="M", length_m=5)],
    ).model_dump_json()
    outcome = _gemini_with_fake(payload).extract(_processed_image())
    assert outcome.mode is ResponseMode.GEMINI
    assert outcome.raw.items[0].category == "Pipe"


def test_gemini_malformed_json_raises() -> None:
    with pytest.raises(ExtractionError):
        _gemini_with_fake("not json {{{").extract(_processed_image())


def test_gemini_empty_response_raises() -> None:
    with pytest.raises(ExtractionError):
        _gemini_with_fake("").extract(_processed_image())


def test_gemini_provider_error_raises() -> None:
    with pytest.raises(ExtractionError):
        _gemini_with_fake("", raises=RuntimeError("network down")).extract(_processed_image())


# --- Resilient fallback -----------------------------------------------------


class _AlwaysFailing:
    @property
    def mode(self) -> ResponseMode:
        return ResponseMode.GEMINI

    def extract(self, image: ProcessedImage) -> ExtractionOutcome:
        raise ExtractionError("boom")


def test_resilient_falls_back_to_mock_with_warning() -> None:
    resilient = ResilientExtractor(primary=_AlwaysFailing())
    outcome = resilient.extract(_processed_image())
    assert outcome.mode is ResponseMode.MOCK
    assert any("unavailable" in w.lower() for w in outcome.warnings)
