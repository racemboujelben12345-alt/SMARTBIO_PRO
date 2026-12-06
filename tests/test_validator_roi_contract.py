import pandas as pd
import pytest

from smartbio.validator import validate_canonical


def _row(roi_type):
    return {
        "patient_id": "P001",
        "image_id": "P001-image-01",
        "image_path": "images/P001.jpg",
        "source_dataset": "test-fixture",
        "biomarker": "hemoglobin",
        "target_value": 12.3,
        "target_unit": "g/dL",
        "roi_type": roi_type,
        "roi_x0": 10,
        "roi_y0": 10,
        "roi_x1": 50,
        "roi_y1": 50,
        "image_width": 100,
        "image_height": 100,
    }


def test_exploratory_tongue_roi_is_preserved_for_ingestion_with_warning():
    result = validate_canonical(pd.DataFrame([_row("tongue")]))
    assert result["valid"], result["errors"]
    assert any("not quantitatively approved" in warning for warning in result["warnings"])


def test_exploratory_tongue_roi_is_rejected_for_quantitative_use():
    result = validate_canonical(
        pd.DataFrame([_row("tongue")]),
        require_roi_provenance=True,
    )
    assert not result["valid"]
    assert any("not quantitatively approved" in error for error in result["errors"])


def test_unknown_roi_label_is_rejected_even_during_ingestion():
    result = validate_canonical(pd.DataFrame([_row("unknown-body-part")]))
    assert not result["valid"]
    assert any("Invalid ROI labels" in error for error in result["errors"])


def test_approved_conjunctiva_roi_passes_strict_roi_gate():
    result = validate_canonical(
        pd.DataFrame([_row("conjunctiva")]),
        require_roi_provenance=True,
    )
    assert result["valid"], result["errors"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("roi_x0", 10.5),
        ("roi_x0", True),
        ("image_width", 100.5),
        ("image_width", True),
        ("image_height", float("inf")),
    ],
)
def test_fractional_or_nonfinite_roi_geometry_is_not_truncated(field, value):
    row = _row("conjunctiva")
    row[field] = value
    result = validate_canonical(
        pd.DataFrame([row]),
        require_roi_provenance=True,
    )
    assert not result["valid"]
    assert any("must be finite integers" in error for error in result["errors"])


def test_nonfinite_or_boolean_roi_coordinates_rejected_without_image_dimensions():
    for field, value in (("roi_x0", float("inf")), ("roi_x0", True)):
        row = _row("conjunctiva")
        del row["image_width"]
        del row["image_height"]
        row[field] = value
        result = validate_canonical(pd.DataFrame([row]))
        assert not result["valid"]


def test_lowercase_biomarker_contract_does_not_silently_normalize():
    row = _row("conjunctiva")
    row["biomarker"] = "Hemoglobin"
    result = validate_canonical(pd.DataFrame([row]))
    assert not result["valid"]
    assert any("Unknown biomarkers" in error for error in result["errors"])


@pytest.mark.parametrize("value", [True, False])
def test_boolean_target_value_is_rejected(value):
    row = _row("conjunctiva")
    row["target_value"] = value
    result = validate_canonical(pd.DataFrame([row]))
    assert not result["valid"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("image_width", True),
        ("image_width", False),
        ("image_height", True),
        ("image_height", False),
    ],
)
def test_boolean_image_dimensions_are_rejected(field, value):
    row = _row("conjunctiva")
    row[field] = value
    result = validate_canonical(
        pd.DataFrame([row]),
        require_roi_provenance=True,
    )
    assert not result["valid"]


def test_duplicate_dataframe_indices_validate_each_roi_row_independently():
    first = _row("conjunctiva")
    second = _row("conjunctiva")
    second["roi_x1"] = 150
    frame = pd.DataFrame([first, second], index=[7, 7])
    result = validate_canonical(frame)
    assert not result["valid"]
    assert any("Invalid ROI geometry" in error for error in result["errors"])


def test_fractional_roi_coordinates_rejected_when_dimensions_are_missing():
    row = _row("conjunctiva")
    del row["image_width"]
    del row["image_height"]
    row["roi_x0"] = 10.5

    result = validate_canonical(pd.DataFrame([row]))

    assert not result["valid"]
    assert any("finite integers" in error for error in result["errors"])


def test_fractional_image_dimensions_rejected_when_roi_coordinates_are_missing():
    row = _row("conjunctiva")
    row["roi_x0"] = None
    row["image_width"] = 100.5

    result = validate_canonical(pd.DataFrame([row]))

    assert not result["valid"]
    assert any("finite integers" in error for error in result["errors"])
