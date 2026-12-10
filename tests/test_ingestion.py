import pandas as pd
import pytest

from smartbio.ingestion import ingest_sewa_local, load_metadata_table


def test_load_csv_and_ingest(tmp_path):
    raw = pd.DataFrame(
        [{
            "patient_uuid": "p1",
            "cbc_hgb_g_dl": 9.4,
            "image_conjunctiva": "p1/conj.jpg",
            "camera_meta_conjunctiva": '{"android.sensor.exposureTime": 8000000}',
        }]
    )
    source = tmp_path / "sewa.csv"
    raw.to_csv(source, index=False)

    loaded = load_metadata_table(source)
    assert list(loaded.columns) == list(raw.columns)

    output = tmp_path / "canonical.csv"
    result = ingest_sewa_local(source, output_path=output)

    assert output.exists()
    assert len(result) == 1
    assert result.loc[0, "patient_id"] == "p1"
    assert result.loc[0, "target_unit"] == "g/dL"
    assert result.loc[0, "exposure_us"] == 8000.0


def test_sewa_ingestion_refuses_to_overwrite_existing_output(tmp_path):
    source = tmp_path / "sewa.csv"
    pd.DataFrame([{
        "patient_uuid": "p1",
        "cbc_hgb_g_dl": 9.4,
        "image_conjunctiva": "p1/conj.jpg",
    }]).to_csv(source, index=False)

    output = tmp_path / "canonical.csv"
    sentinel = "preserve this existing output"
    output.write_text(sentinel, encoding="utf-8")

    with pytest.raises(ValueError, match="output already exists"):
        ingest_sewa_local(source, output_path=output)

    assert output.read_text(encoding="utf-8") == sentinel


def test_sewa_ingestion_auto_rejects_survey_only_data(tmp_path):
    source = tmp_path / "sewa_survey_auto.csv"
    pd.DataFrame([{
        "participant_uuid": "participant-02",
        "survey_haemoglobin": 9.8,
        "image_conjunctiva": "participant-02/conj.jpg",
    }]).to_csv(source, index=False)

    with pytest.raises(ValueError, match="target_kind='survey' explicitly"):
        ingest_sewa_local(source, output_path=tmp_path / "auto.csv")


def test_missing_local_file_fails_closed(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_metadata_table(tmp_path / "missing.parquet")


def test_unsupported_format_fails_closed(tmp_path):
    path = tmp_path / "metadata.txt"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported metadata format"):
        load_metadata_table(path)
def test_neojaundice_ingestion_preserves_patient_ids(tmp_path):
    from smartbio.ingestion import ingest_neojaundice_local

    images_dir = tmp_path / "images"
    images_dir.mkdir()

    for name in ["0003-1.jpg", "0003-2.jpg"]:
        (images_dir / name).touch()

    source = tmp_path / "neojaundice.csv"
    pd.DataFrame([
        {
            "patient_id": "0003",
            "image_idx": "0003-1.jpg",
            "blood(mg/dL)": 12.2,
            "Treatment": 0,
        },
        {
            "patient_id": "0003",
            "image_idx": "0003-2.jpg",
            "blood(mg/dL)": 12.2,
            "Treatment": 0,
        },
    ]).to_csv(source, index=False)

    output = tmp_path / "processed" / "canonical.csv"

    result = ingest_neojaundice_local(
        source,
        images_dir=images_dir,
        output_path=output,
    )

    assert len(result) == 2
    assert result["patient_id"].eq("0003").all()
    assert result["biomarker"].eq("bilirubin").all()
    assert result["target_value"].eq(12.2).all()
    assert "Treatment" not in result.columns
    assert result["reference_type"].isna().all()
    assert output.exists()


def _write_yakimov_fixture(tmp_path):
    import json
    from PIL import Image

    images_dir = tmp_path / "yakimov_images"
    images_dir.mkdir()

    rows = []
    for patient, hb in [("0001", 125.0), ("0002", 139.0)]:
        # The source files have .jpg names but PNG image content.
        Image.new("RGB", (80, 60), color=(120, 130, 140)).save(
            images_dir / f"{patient}.jpg",
            format="PNG",
        )
        rows.append({
            "PATIENT_ID": patient,
            "HB_LEVEL_GperL": hb,
            "NAIL_BOUNDING_BOXES": json.dumps([
                [5, 5, 20, 20],
                [5, 25, 20, 40],
                [5, 45, 20, 60],
            ]),
            "SKIN_BOUNDING_BOXES": json.dumps([
                [25, 5, 45, 20],
                [25, 25, 45, 40],
                [25, 45, 45, 60],
            ]),
        })

    metadata = tmp_path / "yakimov_metadata.csv"
    pd.DataFrame(rows).to_csv(metadata, index=False)
    return metadata, images_dir


def test_yakimov_ingestion_writes_canonical_and_roi_outputs(tmp_path):
    from smartbio.ingestion import ingest_yakimov_local

    metadata, images_dir = _write_yakimov_fixture(tmp_path)
    output_dir = tmp_path / "yakimov_output"

    canonical, rois = ingest_yakimov_local(
        metadata,
        images_dir=images_dir,
        output_dir=output_dir,
    )

    assert len(canonical) == 2
    assert canonical["patient_id"].tolist() == ["0001", "0002"]
    assert canonical["target_value"].tolist() == [12.5, 13.9]
    assert canonical["target_unit"].eq("g/dL").all()
    assert canonical["image_format"].eq("PNG").all()

    assert len(rois) == 12
    assert set(rois["anatomical_region"]) == {"nail", "skin"}
    assert set(rois["finger"]) == {"index", "middle", "ring"}
    assert not any("target_value" in column.lower() for column in rois.columns)

    assert sorted(path.name for path in output_dir.iterdir()) == [
        "canonical.csv",
        "roi_annotations.csv",
    ]
    saved_canonical = pd.read_csv(
        output_dir / "canonical.csv",
        dtype={"patient_id": "string"},
    )
    saved_rois = pd.read_csv(
        output_dir / "roi_annotations.csv",
        dtype={"patient_id": "string"},
    )
    assert saved_canonical["patient_id"].tolist() == ["0001", "0002"]
    assert len(saved_rois) == 12


def test_yakimov_ingestion_refuses_existing_output_directory(tmp_path):
    from smartbio.ingestion import ingest_yakimov_local

    metadata, images_dir = _write_yakimov_fixture(tmp_path)
    output_dir = tmp_path / "already_exists"
    output_dir.mkdir()
    sentinel = output_dir / "keep.txt"
    sentinel.write_text("preserve", encoding="utf-8")

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        ingest_yakimov_local(
            metadata,
            images_dir=images_dir,
            output_dir=output_dir,
        )

    assert sentinel.read_text(encoding="utf-8") == "preserve"


def test_yakimov_ingestion_does_not_publish_partial_output(tmp_path, monkeypatch):
    from smartbio.ingestion import ingest_yakimov_local

    metadata, images_dir = _write_yakimov_fixture(tmp_path)
    output_dir = tmp_path / "yakimov_output"
    original_to_csv = pd.DataFrame.to_csv
    calls = {"count": 0}

    def fail_on_second_write(self, *args, **kwargs):
        calls["count"] += 1
        if calls["count"] == 2:
            raise OSError("simulated ROI CSV write failure")
        return original_to_csv(self, *args, **kwargs)

    monkeypatch.setattr(pd.DataFrame, "to_csv", fail_on_second_write)

    with pytest.raises(OSError, match="simulated ROI CSV write failure"):
        ingest_yakimov_local(
            metadata,
            images_dir=images_dir,
            output_dir=output_dir,
        )

    assert not output_dir.exists()
    assert not list(tmp_path.glob(".yakimov_output.tmp-*"))


def test_sewa_ingestion_explicit_target_views_do_not_mix_references(tmp_path):
    source = tmp_path / "sewa_targets.csv"
    pd.DataFrame([{
        "participant_uuid": "participant-01",
        "cbc_hgb_gdl": 10.2,
        "haemoglobin_gdl": 11.4,
        "image_conjunctiva": "participant-01/conj.jpg",
    }]).to_csv(source, index=False)

    cbc = ingest_sewa_local(
        source, output_path=tmp_path / "cbc.csv", target_kind="cbc"
    )
    venous = ingest_sewa_local(
        source, output_path=tmp_path / "venous.csv", target_kind="venous"
    )

    assert cbc["target_value"].tolist() == [10.2]
    assert cbc["reference_method"].tolist() == ["complete_blood_count"]
    assert venous["target_value"].tolist() == [11.4]
    assert venous["reference_method"].tolist() == ["venous_blood_draw"]


def test_sewa_ingestion_auto_rejects_both_lab_targets(tmp_path):
    source = tmp_path / "sewa_ambiguous.csv"
    pd.DataFrame([{
        "participant_uuid": "participant-01",
        "cbc_hgb_gdl": 10.2,
        "haemoglobin_gdl": 11.4,
        "image_conjunctiva": "participant-01/conj.jpg",
    }]).to_csv(source, index=False)

    with pytest.raises(ValueError, match="both CBC and venous Hb"):
        ingest_sewa_local(source, output_path=tmp_path / "auto.csv")


def test_sewa_ingestion_survey_is_explicitly_self_reported(tmp_path):
    source = tmp_path / "sewa_survey.csv"
    pd.DataFrame([{
        "participant_uuid": "participant-02",
        "survey_haemoglobin": 9.8,
        "image_conjunctiva": "participant-02/conj.jpg",
    }]).to_csv(source, index=False)

    result = ingest_sewa_local(
        source, output_path=tmp_path / "survey.csv", target_kind="survey"
    )

    assert result["target_value"].tolist() == [9.8]
    assert result["reference_type"].tolist() == ["self_reported"]
    assert result["reference_measurement_id"].isna().all()
