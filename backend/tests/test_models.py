"""Unit tests for the MTO domain models.

These lock down the validation contract: hard invariants must reject, soft
heuristics must warn (not reject), and derived behaviour (renumbering, clamping,
blank-collapsing) must hold.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.models import (
    CompleteMTOResponse,
    DrawingMetadata,
    MaterialCategory,
    MTOItem,
    MTOResult,
    ResponseMode,
    Summary,
    Unit,
)


def _make_item(**overrides: object) -> MTOItem:
    """Build a valid pipe item, overriding fields per test."""
    defaults: dict[str, object] = {
        "item_number": 1,
        "category": MaterialCategory.PIPE,
        "description": "Pipe, ASTM A106 Gr.B",
        "quantity": 3.5,
        "unit": Unit.M,
        "length_m": 3.5,
    }
    defaults.update(overrides)
    return MTOItem(**defaults)  # type: ignore[arg-type]


# --- Hard invariants (must reject) -----------------------------------------


def test_negative_quantity_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _make_item(quantity=-1)


def test_negative_length_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _make_item(length_m=-0.5)


def test_empty_description_is_rejected() -> None:
    with pytest.raises(ValidationError):
        _make_item(description="")


def test_item_number_must_be_positive() -> None:
    with pytest.raises(ValidationError):
        _make_item(item_number=0)


# --- Confidence handling ----------------------------------------------------


def test_confidence_out_of_range_is_rejected_by_field_constraint() -> None:
    # The field's ge/le bounds reject clearly invalid input before clamping.
    with pytest.raises(ValidationError):
        _make_item(confidence=2.0)


def test_confidence_is_rounded() -> None:
    item = _make_item(confidence=0.123456)
    assert item.confidence == 0.123


# --- Soft heuristics (must warn, not reject) --------------------------------


def test_non_pipe_with_length_is_accepted_but_warns() -> None:
    item = _make_item(
        category=MaterialCategory.FLANGE,
        unit=Unit.EA,
        quantity=2,
        length_m=1.0,
    )
    # Accepted (no exception) ...
    assert item.category is MaterialCategory.FLANGE
    # ... but flagged.
    assert any("carries a length" in w for w in item.consistency_warnings)


def test_pipe_without_length_warns() -> None:
    item = _make_item(length_m=None)
    assert any("no length" in w for w in item.consistency_warnings)


# --- Normalisation behaviours ----------------------------------------------


def test_blank_metadata_fields_become_none() -> None:
    meta = DrawingMetadata(drawing_number="   ", line_number="ISO-1")
    assert meta.drawing_number is None
    assert meta.line_number == "ISO-1"


def test_items_are_renumbered_contiguously() -> None:
    items = [
        _make_item(item_number=5),
        _make_item(item_number=99),
        _make_item(item_number=2),
    ]
    result = MTOResult(
        metadata=DrawingMetadata(),
        items=items,
        summary=Summary(total_items=3),
    )
    assert [i.item_number for i in result.items] == [1, 2, 3]


# --- Enum helpers -----------------------------------------------------------


def test_only_pipe_is_continuous() -> None:
    assert MaterialCategory.PIPE.is_continuous is True
    assert MaterialCategory.VALVE.is_continuous is False


def test_metres_is_the_length_unit() -> None:
    assert Unit.M.is_length_unit is True
    assert Unit.EA.is_length_unit is False


# --- Response envelope ------------------------------------------------------


def test_complete_response_serialises_mode_and_status() -> None:
    response = CompleteMTOResponse(
        mode=ResponseMode.MOCK,
        result=MTOResult(
            metadata=DrawingMetadata(),
            items=[_make_item()],
            summary=Summary(total_items=1, total_pipe_length_m=3.5),
        ),
    )
    dumped = response.model_dump(mode="json")
    assert dumped["mode"] == "mock"
    assert dumped["status"] == "completed"
    assert dumped["result"]["items"][0]["item_number"] == 1
