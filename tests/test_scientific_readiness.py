import pandas as pd

from smartbio.readiness import assess_quantitative_eligibility


def _valid_frame():
    rows = []
    for index in range(2):
        rows.append({
            "patient_id": "P001",
            "image_id": f"P001-image-{index}",
            "image_path": f"images/P001-{index}.jpg",
            "source_dataset": "synthetic-test-fixture",
            "biomarker": "hemoglobin",
            "target_value": 12.0,
            "target_unit": "g/dL",
            "target_source": "documented CBC",
            "reference_method": "complete_blood_count",
            "reference_measurement_id": "CBC-P001",
            "reference_type": "laboratory",
            "target_time_delta_min": 10.0,
            "roi_type": "conjunctiva",
            "roi_x0": 10,
            "roi_y0": 10,
            "roi_x1": 50,
            "roi_y1": 50,
            "image_width": 100,
            "image_height": 100,
            "device_model": "ResearchPhone-A",
            "illumination": "flash",
            "acquisition_id": f"P001-acq-{index}",
            "exposure_us": 8000,
            "iso": 100,
            "white_balance_mode": "locked",
            "working_distance_mm": 80,
            "incidence_angle_deg": 0,
            "image_format": "jpg",
            "bit_depth": 8,
            "raw_available": False,
        })
    return pd.DataFrame(rows)


def test_complete_quantitative_contract_passes_and_allows_shared_lab_reference():
    result = assess_quantitative_eligibility(_valid_frame())
    assert result["valid"], result["errors"]
    assert result["status"] == "PASS"


def test_missing_acquisition_metadata_fails_quantitative_eligibility():
    frame = _valid_frame()
    frame.loc[0, "working_distance_mm"] = None
    result = assess_quantitative_eligibility(frame)
    assert not result["valid"]
    assert any("working_distance_mm" in error for error in result["errors"])


def test_missing_target_provenance_fails_quantitative_eligibility():
    frame = _valid_frame().drop(columns=["reference_method"])
    result = assess_quantitative_eligibility(frame)
    assert not result["valid"]
    assert any("reference_method" in error for error in result["errors"])


def test_exploratory_roi_is_not_quantitatively_eligible():
    frame = _valid_frame()
    frame.loc[0, "roi_type"] = "tongue"
    result = assess_quantitative_eligibility(frame)
    assert not result["valid"]
    assert any("not quantitatively approved" in error for error in result["errors"])


def test_missing_acquisition_identity_fails_quantitative_eligibility():
    frame = _valid_frame().drop(columns=["acquisition_id"])
    result = assess_quantitative_eligibility(frame)
    assert not result["valid"]
    assert any("acquisition_id" in error for error in result["errors"])


def test_empty_dataset_fails_closed():
    result = assess_quantitative_eligibility(pd.DataFrame())
    assert not result["valid"]
    assert result["status"] == "FAIL"
