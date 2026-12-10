import pandas as pd
import pytest

from smartbio.experimental_intake import audit_experimental_intake


def valid_row():
    return {
        "patient_id": "P01", "image_id": "I01", "image_path": "img.jpg",
        "source_dataset": "local", "biomarker": "hemoglobin", "target_value": 12.3,
        "target_unit": "g/dL", "target_source": "lab", "reference_method": "CBC",
        "reference_measurement_id": "R01", "reference_type": "laboratory",
        "roi_type": "conjunctiva", "device_model": "Device-A", "illumination": "flash",
        "acquisition_id": "A01", "exposure_us": 10000, "iso": 100,
        "white_balance_mode": "locked", "working_distance_mm": 100,
        "incidence_angle_deg": 0,
        "image_width": 640, "image_height": 480,
        "roi_x0": 100, "roi_y0": 100, "roi_x1": 300, "roi_y1": 300,
    }


def test_missing_quantitative_metadata_fails(tmp_path):
    row = valid_row()
    row["iso"] = None
    frame = pd.DataFrame([row])
    report = audit_experimental_intake(frame, data_root=tmp_path, require_assets=False)
    assert not report["passed"]
    assert any("iso" in e for e in report["errors"])


@pytest.mark.parametrize("mode", ["locked", "manual", "fixed"])
def test_explicit_locked_white_balance_modes_pass(tmp_path, mode):
    row = valid_row()
    row["white_balance_mode"] = mode
    report = audit_experimental_intake(
        pd.DataFrame([row]), data_root=tmp_path, require_assets=False
    )
    assert report["passed"], report["errors"]


@pytest.mark.parametrize(
    "mode", ["auto", "awb", "automatic", "device_default", "OFF", "", None, "unknown"]
)
def test_unlocked_or_missing_white_balance_fails(tmp_path, mode):
    row = valid_row()
    row["white_balance_mode"] = mode
    report = audit_experimental_intake(
        pd.DataFrame([row]), data_root=tmp_path, require_assets=False
    )
    assert not report["passed"]
    assert any(
        "white balance" in error.lower() or "white_balance_mode" in error.lower()
        for error in report["errors"]
    )


def test_missing_asset_fails(tmp_path):
    report = audit_experimental_intake(pd.DataFrame([valid_row()]), data_root=tmp_path)
    assert not report["passed"]
    assert any("asset does not exist" in e for e in report["errors"])


def test_repeated_patient_reference_and_acquisition_are_allowed(tmp_path):
    first = valid_row()
    second = valid_row()
    second["image_id"] = "I02"
    frame = pd.DataFrame([first, second])
    report = audit_experimental_intake(frame, data_root=tmp_path, require_assets=False)
    assert report["passed"]


def test_duplicate_image_identity_fails(tmp_path):
    first = valid_row()
    second = valid_row()
    frame = pd.DataFrame([first, second])
    report = audit_experimental_intake(frame, data_root=tmp_path, require_assets=False)
    assert not report["passed"]
    assert any("Duplicate identity values in image_id" in e for e in report["errors"])


def test_missing_roi_geometry_fails(tmp_path):
    row = valid_row()
    row["roi_x0"] = None
    report = audit_experimental_intake(pd.DataFrame([row]), data_root=tmp_path, require_assets=False)
    assert not report["passed"]
    assert any("invalid ROI geometry" in e for e in report["errors"])


@pytest.mark.parametrize("target", [float("inf"), -float("inf"), -1.0, True])
def test_invalid_or_nonfinite_target_value_fails(tmp_path, target):
    row = valid_row()
    row["target_value"] = target
    report = audit_experimental_intake(pd.DataFrame([row]), data_root=tmp_path, require_assets=False)
    assert not report["passed"]
    assert any("target_value" in e for e in report["errors"])


def test_unvalidated_reference_type_fails(tmp_path):
    row = valid_row()
    row["reference_type"] = "self_reported"
    report = audit_experimental_intake(pd.DataFrame([row]), data_root=tmp_path, require_assets=False)
    assert not report["passed"]
    assert any("reference_type" in e for e in report["errors"])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("exposure_us", 0),
        ("exposure_us", float("inf")),
        ("iso", 0),
        ("working_distance_mm", 0),
        ("incidence_angle_deg", 91),
        ("incidence_angle_deg", float("inf")),
    ],
)
def test_nonfinite_or_out_of_range_acquisition_values_fail(tmp_path, field, value):
    row = valid_row()
    row[field] = value
    report = audit_experimental_intake(pd.DataFrame([row]), data_root=tmp_path, require_assets=False)
    assert not report["passed"]
    assert any(field in e for e in report["errors"])


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("roi_x0", 10.5),
        ("roi_x0", True),
        ("roi_x1", float("inf")),
        ("image_width", 640.5),
        ("image_height", True),
    ],
)
def test_fractional_boolean_or_nonfinite_roi_metadata_fails(tmp_path, field, value):
    row = valid_row()
    row[field] = value
    report = audit_experimental_intake(pd.DataFrame([row]), data_root=tmp_path, require_assets=False)
    assert not report["passed"]
    assert any("invalid ROI geometry" in e for e in report["errors"])

def test_missing_image_path_fails_even_without_asset_checks(tmp_path):
    row = valid_row()
    row["image_path"] = None

    report = audit_experimental_intake(
        pd.DataFrame([row]),
        data_root=tmp_path,
        require_assets=False,
    )

    assert not report["passed"]
    assert any("missing required field image_path" in e for e in report["errors"])
