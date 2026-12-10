
import numpy as np
import pandas as pd
import pytest

from smartbio.dataset_adapters import (
    adapt_sewa_metadata,
    build_fingertip_manifest,
    adapt_neojaundice,
    adapt_yakimov_metadata,
    adapt_yakimov_roi_annotations,
)
from smartbio.target_provenance import validate_target_provenance


def _sewa_row(*, target_fields=None, camera_meta=None):
    row = {
        "patient_uuid": "p1",
        "cbc_hgb_g_dl": "9.4",
        "survey_device_modal": "Samsung S24",
        "image_conjunctiva": {"path": "p1/conj.jpeg"},
    }
    if target_fields:
        row.update(target_fields)
    if camera_meta is not None:
        row["camera_meta_conjunctiva"] = camera_meta
    return row


def test_sewa_adapter_expands_modalities_and_preserves_missing_physics():
    frame = pd.DataFrame([_sewa_row(camera_meta={
        "android.sensor.exposureTime": {"result": "8000000"},
        "android.sensor.sensitivity": {"result": "100"},
    })])
    out = adapt_sewa_metadata(frame)

    assert len(out) == 1
    assert out.iloc[0]["target_value"] == pytest.approx(9.4)
    assert out.iloc[0]["reference_type"] == "laboratory"
    assert out.iloc[0]["exposure_us"] == pytest.approx(8000)
    assert out.iloc[0]["iso"] == pytest.approx(100)
    assert pd.isna(out.iloc[0]["working_distance_mm"])
    assert pd.isna(out.iloc[0]["incidence_angle_deg"])
    assert pd.isna(out.iloc[0]["illumination"])


def test_sewa_adapter_supports_published_flattened_schema():
    frame = pd.DataFrame([{
        "participant_uuid": "participant-001",
        "haemoglobin_gdl": 10.1,
        "device_model": "Samsung Galaxy S24",
        "image_conjunctiva": "participants/participant-001/conj.jpeg",
        "cam_Anemia_Conjunctiva_exposure_ns": 9_995_000,
        "cam_Anemia_Conjunctiva_iso": 34,
        "cam_Anemia_Conjunctiva_awb_mode": "OFF",
        "cam_Anemia_Conjunctiva_flash_mode": 0,
    }])

    out = adapt_sewa_metadata(frame)

    assert len(out) == 1
    row = out.iloc[0]
    assert row["patient_id"] == "participant-001"
    assert row["target_value"] == pytest.approx(10.1)
    assert row["target_source"] == "SEWA Rural venous haemoglobin"
    assert row["reference_type"] == "laboratory"
    assert row["reference_method"] == "venous_blood_draw"
    assert row["exposure_us"] == pytest.approx(9995)
    assert row["iso"] == pytest.approx(34)
    assert row["white_balance_mode"] == "OFF"
    assert pd.isna(row["illumination"])
    assert row["device_model"] == "Samsung Galaxy S24"


def test_sewa_auto_mode_rejects_ambiguous_cbc_and_venous_targets():
    frame = pd.DataFrame([
        _sewa_row(target_fields={"haemoglobin_gdl": 10.4})
    ])

    with pytest.raises(ValueError, match="both CBC and venous Hb"):
        adapt_sewa_metadata(frame)


def test_sewa_explicit_target_views_keep_cbc_and_venous_separate():
    frame = pd.DataFrame([
        _sewa_row(target_fields={"haemoglobin_gdl": 10.4})
    ])

    cbc = adapt_sewa_metadata(frame, target_kind="cbc")
    venous = adapt_sewa_metadata(frame, target_kind="venous")

    assert len(cbc) == 1
    assert len(venous) == 1

    assert cbc.iloc[0]["target_value"] == pytest.approx(9.4)
    assert cbc.iloc[0]["reference_method"] == "complete_blood_count"
    assert cbc.iloc[0]["target_source"] == "SEWA Rural CBC"

    assert venous.iloc[0]["target_value"] == pytest.approx(10.4)
    assert venous.iloc[0]["reference_method"] == "venous_blood_draw"
    assert venous.iloc[0]["target_source"] == (
        "SEWA Rural venous haemoglobin"
    )

    assert pd.isna(cbc.iloc[0]["reference_measurement_id"])
    assert pd.isna(venous.iloc[0]["reference_measurement_id"])


def test_sewa_auto_mode_accepts_venous_only_target():
    frame = pd.DataFrame([{
        "participant_uuid": "participant-venous",
        "haemoglobin_gdl": 10.1,
        "image_conjunctiva": "participant-venous/conj.jpeg",
    }])

    out = adapt_sewa_metadata(frame)

    assert len(out) == 1
    assert out.iloc[0]["target_value"] == pytest.approx(10.1)
    assert out.iloc[0]["reference_method"] == "venous_blood_draw"
    assert pd.isna(out.iloc[0]["reference_measurement_id"])


def test_sewa_requires_patient_identity():
    with pytest.raises(ValueError):
        adapt_sewa_metadata(pd.DataFrame([{"cbc_hgb_g_dl": 10}]))


@pytest.mark.parametrize(
    ("flash_value", "expected"),
    [
        (0, None),
        (False, None),
        (1, "flash"),
        (2, "flash"),
        ("OFF", None),
        ("SINGLE", "flash"),
        ("TORCH", "flash"),
        ("ambient", "ambient"),
        ("no_flash", None),
        ("unrecognized-mode", None),
    ],
)
def test_sewa_flash_state_is_decoded_only_when_recognized(
    flash_value, expected
):
    import json

    frame = pd.DataFrame([
        _sewa_row(camera_meta=json.dumps({
            "android.flash.mode": {"result": flash_value},
        }))
    ])

    value = adapt_sewa_metadata(frame).iloc[0]["illumination"]

    if expected is None:
        assert pd.isna(value)
    else:
        assert value == expected


def test_sewa_auto_requires_explicit_selection_for_survey_only_data():
    row = {
        "patient_uuid": "p2",
        "survey_haemoglobin": 11.2,
        "image_conjunctiva": {"path": "p2/conj.jpeg"},
    }
    frame = pd.DataFrame([row])

    with pytest.raises(ValueError, match="target_kind='survey' explicitly"):
        adapt_sewa_metadata(frame)

    out = adapt_sewa_metadata(frame, target_kind="survey")

    assert out.iloc[0]["reference_type"] == "self_reported"
    assert out.iloc[0]["reference_method"] == "survey_record"

    validation = validate_target_provenance(out.iloc[0].to_dict())

    assert not validation["valid"]
    assert pd.isna(out.iloc[0]["reference_measurement_id"])
    assert any(
        "reference_measurement_id" in error
        for error in validation["errors"]
    )


def test_fingertip_requires_explicit_manifest():
    with pytest.raises(ValueError):
        build_fingertip_manifest(
            pd.DataFrame([{"video_path": "x.mp4"}])
        )


def test_fingertip_never_infers_patient_from_filename():
    frame = pd.DataFrame([{
        "patient_id": "P01",
        "video_path": "patient_99.mp4",
        "hemoglobin_gdl": 7.2,
        "reference_measurement_id": "cbc-P01",
    }])

    out = build_fingertip_manifest(frame)

    assert out.iloc[0]["patient_id"] == "P01"
    assert out.iloc[0]["reference_measurement_id"] == "cbc-P01"
    assert out.iloc[0]["reference_type"] == "unknown"
    assert out.iloc[0]["reference_method"] == "unspecified"
    assert out.iloc[0]["target_source"] == "unverified supplied target"
    assert pd.isna(out.iloc[0]["illumination"])


def test_fingertip_preserves_explicit_reference_and_illumination():
    frame = pd.DataFrame([{
        "patient_id": "P01",
        "video_path": "clip01.mp4",
        "hemoglobin_gdl": 7.2,
        "reference_measurement_id": "cbc-P01",
        "target_source": "hospital CBC",
        "reference_method": "complete_blood_count",
        "reference_type": "laboratory",
        "illumination": "ambient",
        "device_model": "Phone X",
        "exposure_us": 10000,
        "iso": 100,
        "white_balance_mode": "locked",
        "working_distance_mm": 50,
        "incidence_angle_deg": 0,
    }])

    out = build_fingertip_manifest(frame)

    assert out.iloc[0]["reference_type"] == "laboratory"
    assert out.iloc[0]["reference_method"] == "complete_blood_count"
    assert out.iloc[0]["illumination"] == "ambient"
    assert out.iloc[0]["device_model"] == "Phone X"




def test_fingertip_does_not_infer_ambient_from_no_flash():
    for label in ("no-flash", "noflash"):
        frame = pd.DataFrame([{
            "patient_id": "P01",
            "video_path": "clip01.mp4",
            "hemoglobin_gdl": 7.2,
            "reference_measurement_id": "cbc-P01",
            "illumination": label,
        }])

        out = build_fingertip_manifest(frame)
        assert pd.isna(out.iloc[0]["illumination"]), label

def test_neojaundice_adapter_maps_images_and_bilirubin(tmp_path):
    images_dir = tmp_path / "images"
    images_dir.mkdir()

    filenames = [
        "0001-1.jpg",
        "0001-2.jpg",
        "0001-3.jpg",
    ]

    for filename in filenames:
        (images_dir / filename).touch()

    frame = pd.DataFrame([
        {
            "patient_id": 1,
            "image_idx": filename,
            "blood(mg/dL)": 12.2,
            "Treatment": 0,
        }
        for filename in filenames
    ])

    out = adapt_neojaundice(
        frame,
        images_dir=images_dir,
    )

    assert len(out) == 3
    assert out["patient_id"].nunique() == 1
    assert out["image_id"].nunique() == 3
    assert out["biomarker"].eq("bilirubin").all()
    assert out["target_unit"].eq("mg/dL").all()
    assert out["target_value"].eq(12.2).all()
    assert "Treatment" not in out.columns
    assert out["reference_type"].isna().all()


@pytest.mark.parametrize(
    "bad_value",
    [
        float("inf"),
        -float("inf"),
        np.bool_(True),
    ],
)
def test_adapters_reject_or_drop_nonfinite_numeric_values(tmp_path, bad_value):
    sewa_out = adapt_sewa_metadata(pd.DataFrame([{
        "participant_uuid": "p1",
        "haemoglobin_gdl": bad_value,
        "image_conjunctiva": "p1/conj.jpg",
    }]), target_kind="venous")
    assert sewa_out.empty

    sewa_cam = adapt_sewa_metadata(pd.DataFrame([{
        "participant_uuid": "p1",
        "haemoglobin_gdl": 11.0,
        "image_conjunctiva": "p1/conj.jpg",
        "cam_Anemia_Conjunctiva_exposure_ns": bad_value,
        "cam_Anemia_Conjunctiva_iso": bad_value,
    }]))
    assert pd.isna(sewa_cam.loc[0, "exposure_us"])
    assert pd.isna(sewa_cam.loc[0, "iso"])

    with pytest.raises(ValueError, match="incomplete provenance"):
        build_fingertip_manifest(pd.DataFrame([{
            "patient_id": "P01",
            "video_path": "clip.mp4",
            "hemoglobin_gdl": bad_value,
            "reference_measurement_id": "R01",
        }]))

    images_dir = tmp_path / "images"
    images_dir.mkdir()
    (images_dir / "0001-1.jpg").touch()
    with pytest.raises(ValueError, match="Invalid bilirubin value"):
        adapt_neojaundice(
            pd.DataFrame([{
                "patient_id": "0001",
                "image_idx": "0001-1.jpg",
                "blood(mg/dL)": bad_value,
            }]),
            images_dir=images_dir,
        )



def test_yakimov_adapter_converts_hb_and_preserves_unknown_fields(tmp_path):
    from PIL import Image

    images_dir = tmp_path / "photo"
    images_dir.mkdir()
    Image.new("RGB", (32, 24)).save(
        images_dir / "001.jpg", format="PNG"
    )
    Image.new("RGB", (32, 24)).save(
        images_dir / "002.jpg", format="JPEG"
    )

    frame = pd.DataFrame([
        {"PATIENT_ID": "001", "HB_LEVEL_GperL": 131},
        {"PATIENT_ID": "002", "HB_LEVEL_GperL": 44},
    ])

    out = adapt_yakimov_metadata(frame, images_dir=images_dir)

    assert len(out) == 2
    assert out["patient_id"].tolist() == ["001", "002"]
    assert out["target_value"].tolist() == pytest.approx([13.1, 4.4])
    assert out["target_unit"].eq("g/dL").all()
    assert out["biomarker"].eq("hemoglobin").all()
    assert out["source_dataset"].eq("Yakimov_2024_HB").all()
    assert out.iloc[0]["image_path"] == str(images_dir / "001.jpg")
    assert out["image_format"].tolist() == ["PNG", "JPEG"]

    for column in (
        "reference_measurement_id",
        "target_time_delta_min",
        "roi_type",
        "roi_x0",
        "roi_y0",
        "roi_x1",
        "roi_y1",
        "acquisition_id",
        "device_model",
        "illumination",
        "exposure_us",
        "iso",
        "white_balance_mode",
        "working_distance_mm",
        "incidence_angle_deg",
    ):
        assert pd.isna(out.iloc[0][column]), column

    assert out.iloc[0]["reference_type"] == "laboratory"


def test_yakimov_rejects_duplicate_patient_ids(tmp_path):
    from PIL import Image

    images_dir = tmp_path / "photo"
    images_dir.mkdir()
    Image.new("RGB", (32, 24)).save(images_dir / "P01.jpg")

    frame = pd.DataFrame([
        {"PATIENT_ID": "P01", "HB_LEVEL_GperL": 120},
        {"PATIENT_ID": "P01", "HB_LEVEL_GperL": 125},
    ])

    with pytest.raises(ValueError, match="Duplicate Yakimov patient"):
        adapt_yakimov_metadata(frame, images_dir=images_dir)


def test_yakimov_metadata_rejects_corrupt_image(tmp_path):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()
    (images_dir / "P01.jpg").write_bytes(b"not-a-real-image")

    frame = pd.DataFrame([
        {"PATIENT_ID": "P01", "HB_LEVEL_GperL": 120},
    ])

    with pytest.raises(ValueError, match="Cannot read Yakimov image"):
        adapt_yakimov_metadata(frame, images_dir=images_dir)


def test_yakimov_rejects_missing_image(tmp_path):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()

    frame = pd.DataFrame([
        {"PATIENT_ID": "P99", "HB_LEVEL_GperL": 120},
    ])

    with pytest.raises(ValueError, match="image not found"):
        adapt_yakimov_metadata(frame, images_dir=images_dir)


@pytest.mark.parametrize(
    "bad_value",
    [0, -1, float("inf"), float("nan"), True, "not-a-number"],
)
def test_yakimov_rejects_invalid_hb_values(tmp_path, bad_value):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()
    (images_dir / "P01.jpg").touch()

    frame = pd.DataFrame([
        {"PATIENT_ID": "P01", "HB_LEVEL_GperL": bad_value},
    ])

    with pytest.raises(ValueError, match="Invalid Yakimov Hb value"):
        adapt_yakimov_metadata(frame, images_dir=images_dir)


def test_yakimov_requires_explicit_source_columns(tmp_path):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()

    with pytest.raises(ValueError, match="PATIENT_ID"):
        adapt_yakimov_metadata(
            pd.DataFrame([{"wrong_id": "P01", "HB_LEVEL_GperL": 120}]),
            images_dir=images_dir,
        )

def test_yakimov_roi_sidecar_creates_six_linked_annotations_per_image(
    tmp_path,
):
    from PIL import Image

    images_dir = tmp_path / "photo"
    images_dir.mkdir()
    Image.new("RGB", (800, 600)).save(images_dir / "001.jpg")
    Image.new("RGB", (800, 600)).save(images_dir / "002.jpg")

    frame = pd.DataFrame([
        {
            "PATIENT_ID": "001",
            "NAIL_BOUNDING_BOXES":
                "[[251,447,302,505],[123,429,183,483],[49,459,104,520]]",
            "SKIN_BOUNDING_BOXES":
                "[[267,586,324,627],[148,556,200,614],[49,592,96,630]]",
        },
        {
            "PATIENT_ID": "002",
            "NAIL_BOUNDING_BOXES":
                "[[10,20,40,60],[50,70,90,110],[100,120,140,160]]",
            "SKIN_BOUNDING_BOXES":
                "[[15,25,45,65],[55,75,95,115],[105,125,145,165]]",
        },
    ])

    out = adapt_yakimov_roi_annotations(frame, images_dir=images_dir)

    assert len(out) == 12
    assert out["patient_id"].nunique() == 2
    assert out["image_id"].nunique() == 2
    assert out["roi_id"].is_unique
    assert out.groupby("image_id").size().eq(6).all()
    assert out.groupby(
        ["image_id", "anatomical_region"]
    ).size().eq(3).all()
    assert set(out["anatomical_region"]) == {"nail", "skin"}
    assert set(out["finger"]) == {"index", "middle", "ring"}

    first = out.iloc[0]
    assert first["patient_id"] == "001"
    assert first["image_id"] == "001:photo"
    assert first["anatomical_region"] == "nail"
    assert first["finger"] == "index"
    assert (
        first["x0"], first["y0"], first["x1"], first["y1"]
    ) == (447, 251, 505, 302)

    assert out["image_width"].eq(800).all()
    assert out["image_height"].eq(600).all()
    assert "target_value" not in out.columns
    assert "HB_LEVEL_GperL" not in out.columns


def test_yakimov_roi_sidecar_rejects_out_of_bounds_boxes(tmp_path):
    from PIL import Image

    images_dir = tmp_path / "photo"
    images_dir.mkdir()
    Image.new("RGB", (800, 600)).save(images_dir / "001.jpg")

    frame = pd.DataFrame([{
        "PATIENT_ID": "001",
        "NAIL_BOUNDING_BOXES":
            "[[251,447,302,805],[123,429,183,483],[49,459,104,520]]",
        "SKIN_BOUNDING_BOXES":
            "[[267,586,324,627],[148,556,200,614],[49,592,96,630]]",
    }])

    with pytest.raises(ValueError, match="outside image bounds"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


def test_yakimov_roi_sidecar_rejects_wrong_box_count(tmp_path):
    from PIL import Image

    images_dir = tmp_path / "photo"
    images_dir.mkdir()
    Image.new("RGB", (800, 600)).save(images_dir / "001.jpg")

    frame = pd.DataFrame([{
        "PATIENT_ID": "001",
        "NAIL_BOUNDING_BOXES": "[[10,20,40,60]]",
        "SKIN_BOUNDING_BOXES":
            "[[267,586,324,627],[148,556,200,614],[49,592,96,630]]",
    }])

    with pytest.raises(ValueError, match="exactly 3 boxes"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


# Additional fail-closed tests for the Yakimov ROI sidecar.

def _yakimov_roi_test_frame(
    patient_id="001",
    nail="[[10,20,40,60],[50,70,90,110],[100,120,140,160]]",
    skin="[[15,25,45,65],[55,75,95,115],[105,125,145,165]]",
):
    return pd.DataFrame([{
        "PATIENT_ID": patient_id,
        "NAIL_BOUNDING_BOXES": nail,
        "SKIN_BOUNDING_BOXES": skin,
    }])


def _yakimov_roi_test_image(images_dir, patient_id="001"):
    from PIL import Image

    images_dir.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (800, 600)).save(images_dir / f"{patient_id}.jpg")


def test_yakimov_roi_sidecar_rejects_invalid_json(tmp_path):
    images_dir = tmp_path / "photo"
    _yakimov_roi_test_image(images_dir)

    frame = _yakimov_roi_test_frame(nail="not-json")

    with pytest.raises(ValueError, match="Invalid JSON"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


@pytest.mark.parametrize(
    "bad_box, expected_error",
    [
        ("[10,20,40]", "Invalid bounding box"),
        ('["top",20,40,60]', "Non-numeric bounding box"),
        ("[10.5,20,40,60]", "Non-integer bounding box"),
    ],
)
def test_yakimov_roi_sidecar_rejects_invalid_coordinates(
    tmp_path, bad_box, expected_error
):
    images_dir = tmp_path / "photo"
    _yakimov_roi_test_image(images_dir)

    nail = (
        f"[{bad_box},[50,70,90,110],[100,120,140,160]]"
    )
    frame = _yakimov_roi_test_frame(nail=nail)

    with pytest.raises(ValueError, match=expected_error):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


@pytest.mark.parametrize("patient_id", [None, "", "../001", "folder/001", r"folder\\001"])
def test_yakimov_roi_sidecar_rejects_invalid_patient_id(
    tmp_path, patient_id
):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()

    frame = _yakimov_roi_test_frame(patient_id=patient_id)

    with pytest.raises(ValueError, match="invalid or missing PATIENT_ID"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


def test_yakimov_roi_sidecar_rejects_duplicate_patient_ids(tmp_path):
    images_dir = tmp_path / "photo"
    _yakimov_roi_test_image(images_dir)

    frame = pd.concat(
        [_yakimov_roi_test_frame(), _yakimov_roi_test_frame()],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="Duplicate Yakimov patient"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


def test_yakimov_roi_sidecar_rejects_missing_image(tmp_path):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()

    frame = _yakimov_roi_test_frame()

    with pytest.raises(ValueError, match="image not found"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


def test_yakimov_roi_sidecar_rejects_corrupt_image(tmp_path):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()
    (images_dir / "001.jpg").write_bytes(b"not-a-real-image")

    frame = _yakimov_roi_test_frame()

    with pytest.raises(ValueError, match="Cannot read Yakimov image"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


def test_yakimov_roi_sidecar_requires_all_source_columns(tmp_path):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()

    frame = pd.DataFrame([{
        "PATIENT_ID": "001",
        "NAIL_BOUNDING_BOXES": "[]",
    }])

    with pytest.raises(ValueError, match="SKIN_BOUNDING_BOXES"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)

@pytest.mark.parametrize(
    "patient_id",
    [1, None, "", " 001 ", "../001", r"folder\\001"],
)
def test_yakimov_metadata_rejects_non_string_or_unsafe_patient_ids(
    tmp_path, patient_id
):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()

    frame = pd.DataFrame([{
        "PATIENT_ID": patient_id,
        "HB_LEVEL_GperL": 120,
    }])

    with pytest.raises(ValueError, match="PATIENT_ID"):
        adapt_yakimov_metadata(frame, images_dir=images_dir)


@pytest.mark.parametrize(
    "patient_id",
    [1, None, "", " 001 ", "../001", r"folder\\001"],
)
def test_yakimov_roi_sidecar_rejects_non_string_or_unsafe_patient_ids(
    tmp_path, patient_id
):
    images_dir = tmp_path / "photo"
    images_dir.mkdir()

    frame = _yakimov_roi_test_frame(patient_id=patient_id)

    with pytest.raises(ValueError, match="PATIENT_ID"):
        adapt_yakimov_roi_annotations(frame, images_dir=images_dir)


def test_sewa_auto_ignores_invalid_cbc_when_venous_is_valid():
    frame = pd.DataFrame([_sewa_row(target_fields={
        "cbc_hgb_g_dl": "not-a-number",
        "haemoglobin_gdl": 12.1,
    })])

    result = adapt_sewa_metadata(frame)

    assert result["target_value"].tolist() == [12.1]
    assert result["target_source"].tolist() == [
        "SEWA Rural venous haemoglobin"
    ]


def test_sewa_auto_rejects_mixed_cbc_and_venous_across_rows():
    frame = pd.DataFrame([
        _sewa_row(),
        {
            "participant_uuid": "p2",
            "haemoglobin_gdl": 10.8,
            "image_conjunctiva": {"path": "p2/conj.jpeg"},
        },
    ])

    with pytest.raises(ValueError, match="both CBC and venous Hb targets"):
        adapt_sewa_metadata(frame)


def test_sewa_auto_uses_dataset_wide_cbc_and_skips_survey_rows():
    frame = pd.DataFrame([
        _sewa_row(),
        {
            "participant_uuid": "p2",
            "survey_haemoglobin": 11.2,
            "image_conjunctiva": {"path": "p2/conj.jpeg"},
        },
    ])

    result = adapt_sewa_metadata(frame)

    assert result["patient_id"].tolist() == ["p1"]
    assert result["target_value"].tolist() == [9.4]
    assert result["target_source"].tolist() == ["SEWA Rural CBC"]
    assert result["reference_type"].tolist() == ["laboratory"]


def test_sewa_auto_uses_dataset_wide_venous_and_skips_survey_rows():
    frame = pd.DataFrame([
        {
            "participant_uuid": "p1",
            "haemoglobin_gdl": 10.5,
            "image_conjunctiva": {"path": "p1/conj.jpeg"},
        },
        {
            "participant_uuid": "p2",
            "survey_haemoglobin": 11.2,
            "image_conjunctiva": {"path": "p2/conj.jpeg"},
        },
    ])

    result = adapt_sewa_metadata(frame)

    assert result["patient_id"].tolist() == ["p1"]
    assert result["target_value"].tolist() == [10.5]
    assert result["target_source"].tolist() == [
        "SEWA Rural venous haemoglobin"
    ]
    assert result["reference_type"].tolist() == ["laboratory"]
