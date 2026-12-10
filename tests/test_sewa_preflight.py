import pandas as pd
import pytest

from smartbio.sewa_preflight import preflight_sewa


def test_preflight_reports_metadata_without_inference():
    frame = pd.DataFrame([{
        "patient_uuid": "p1",
        "cbc_hgb_g_dl": 9.4,
        "image_conjunctiva": "p1/conj.jpg",
        "camera_meta_conjunctiva": "{}",
    }])
    report = preflight_sewa(frame)

    assert report.rows == 1
    assert report.patients == 1
    assert report.target_cbc_available == 1
    assert "conjunctiva" in report.modalities_present
    assert "working_distance_mm" in report.missing_quantitative_fields
    assert report.passed is False


def test_preflight_counts_cbc_and_venous_independently_when_both_exist():
    frame = pd.DataFrame([{
        "participant_uuid": "p-both",
        "cbc_hgb_gdl": 9.4,
        "haemoglobin_gdl": 10.1,
        "survey_haemoglobin": 11.0,
        "image_conjunctiva": "p-both/conj.jpg",
    }])

    report = preflight_sewa(frame)

    assert report.target_cbc_available == 1
    assert report.target_venous_available == 1
    assert report.target_survey_available == 1
    assert report.target_survey_only == 0
    assert report.passed is False


def test_empty_export_fails_closed():
    report = preflight_sewa(pd.DataFrame())
    assert report.passed is False
    assert report.rows == 0


def test_preflight_supports_published_flattened_schema_and_stays_fail_closed():
    frame = pd.DataFrame([
        {
            "participant_uuid": "part-001",
            "cbc_hgb_gdl": 10.4,
            "image_conjunctiva": "part-001/conj.jpg",
            "cam_Anemia_Conjunctiva_exposure_ns": 8_000_000,
        },
        {
            "participant_uuid": "part-002",
            "haemoglobin_gdl": 11.2,
            "image_conjunctiva": "part-002/conj.jpg",
        },
        {
            "participant_uuid": "part-003",
            "survey_haemoglobin": 9.8,
            "image_conjunctiva": "part-003/conj.jpg",
        },
    ])
    report = preflight_sewa(frame)

    assert report.rows == 3
    assert report.patients == 3
    assert report.target_cbc_available == 1
    assert report.target_venous_available == 1
    assert report.target_survey_available == 1
    assert report.target_survey_only == 1
    assert report.camera_metadata_available["conjunctiva"] == 1
    assert report.passed is False

@pytest.mark.parametrize("value", [True, False])
def test_boolean_hb_target_is_not_counted_as_usable(value):
    frame = pd.DataFrame([{
        "patient_uuid": "p1",
        "cbc_hgb_g_dl": value,
        "image_conjunctiva": "p1/conj.jpg",
    }])

    report = preflight_sewa(frame)

    assert report.target_cbc_available == 0
    assert report.target_venous_available == 0
    assert report.target_survey_available == 0
    assert any("No usable Hb target" in e for e in report.errors)


@pytest.mark.parametrize("patient_id", [None, "", "   "])
def test_missing_or_blank_patient_identity_fails(patient_id):
    frame = pd.DataFrame([{
        "patient_uuid": patient_id,
        "cbc_hgb_g_dl": 10.2,
        "image_conjunctiva": "p1/conj.jpg",
    }])

    report = preflight_sewa(frame)

    assert report.passed is False
    assert any("patient" in e.lower() for e in report.errors)


def test_blank_modality_path_is_not_counted_as_present():
    frame = pd.DataFrame([{
        "patient_uuid": "p1",
        "cbc_hgb_g_dl": 10.2,
        "image_conjunctiva": "   ",
    }])

    report = preflight_sewa(frame)

    assert "conjunctiva" not in report.modalities_present


def test_blank_camera_metadata_is_not_counted_as_available():
    frame = pd.DataFrame([{
        "patient_uuid": "p1",
        "cbc_hgb_g_dl": 10.2,
        "image_conjunctiva": "p1/conj.jpg",
        "cam_Anemia_Conjunctiva_exposure_ns": "   ",
    }])

    report = preflight_sewa(frame)

    assert report.camera_metadata_available["conjunctiva"] == 0
