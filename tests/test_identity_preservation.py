"""Regression tests: identity columns keep leading zeros through CSV round trips.

"0001", "01" and "1" are three different patients. Default pandas parsing
would turn all three into the integer 1 and silently merge them.
"""
import json
import sys

import cv2
import numpy as np
import pandas as pd
import pytest
import yaml

from smartbio import cli
from smartbio.features import extract_dataset
from smartbio.schema import IDENTITY_COLUMNS, read_canonical_csv

IDS = ["0001", "01", "1"]


def _run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["smartbio", *argv])
    cli.main()


def _write_png(path, value=120, size=100):
    cv2.imwrite(str(path), np.full((size, size, 3), value, dtype=np.uint8))


def _canonical_rows(tmp_path, ids=IDS, with_images=False):
    rows = []
    for k, pid in enumerate(ids):
        image = tmp_path / f"img_{k}.png"
        if with_images:
            _write_png(image, value=100 + k)  # distinct content per patient
        rows.append({
            "patient_id": pid, "image_id": f"0{k}", "acquisition_id": f"00{k}",
            "reference_measurement_id": f"000{k}", "image_path": str(image),
            "source_dataset": "synthetic", "biomarker": "bilirubin",
            "target_value": 5.0 + k, "target_unit": "mg/dL", "roi_type": "forehead",
            "roi_x0": 10, "roi_y0": 10, "roi_x1": 50, "roi_y1": 50,
            "image_width": 100, "image_height": 100, "exposure_us": 1000.0, "iso": 100,
        })
    return rows


def _write_csv(path, rows):
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_ids_are_ambiguous_without_the_fix(tmp_path):
    """Documents the failure mode: default parsing merges the three IDs."""
    csv = _write_csv(tmp_path / "c.csv", _canonical_rows(tmp_path))
    assert pd.read_csv(csv)["patient_id"].nunique() == 1


def test_read_canonical_csv_preserves_identity_strings(tmp_path):
    csv = _write_csv(tmp_path / "c.csv", _canonical_rows(tmp_path))
    df = read_canonical_csv(csv)
    assert df["patient_id"].tolist() == IDS
    assert df["patient_id"].nunique() == 3
    assert df["image_id"].tolist() == ["00", "01", "02"]
    assert df["acquisition_id"].tolist() == ["000", "001", "002"]
    assert df["reference_measurement_id"].tolist() == ["0000", "0001", "0002"]


def test_read_canonical_csv_keeps_other_columns_numeric(tmp_path):
    csv = _write_csv(tmp_path / "c.csv", _canonical_rows(tmp_path))
    df = read_canonical_csv(csv)
    default = pd.read_csv(csv)
    # Identity columns: string dtype with exact values (pandas 2.x and 3.x).
    expected = {
        "patient_id": IDS,
        "image_id": ["00", "01", "02"],
        "acquisition_id": ["000", "001", "002"],
        "reference_measurement_id": ["0000", "0001", "0002"],
    }
    for column in IDENTITY_COLUMNS:
        assert isinstance(df[column].dtype, pd.StringDtype), column
        assert df[column].tolist() == expected[column], column
    # Every other column keeps exactly the dtype ordinary pd.read_csv() infers,
    # whatever this pandas version's default for text columns is.
    for column in df.columns:
        if column not in IDENTITY_COLUMNS:
            assert df[column].dtype == default[column].dtype, column
    for column in ("target_value", "roi_x0", "roi_x1", "image_width", "exposure_us", "iso"):
        assert pd.api.types.is_numeric_dtype(df[column]), column


def test_read_canonical_csv_tolerates_absent_identity_columns(tmp_path):
    csv = _write_csv(tmp_path / "c.csv", [{"patient_id": "007", "image_path": "a.png"}])
    df = read_canonical_csv(csv)
    assert df["patient_id"].tolist() == ["007"]
    assert "acquisition_id" not in df.columns


def test_missing_identity_stays_missing_not_text(tmp_path):
    csv = tmp_path / "c.csv"
    csv.write_text("patient_id,image_path\n,a.png\n01,b.png\n", encoding="utf-8")
    df = read_canonical_csv(csv)
    assert pd.isna(df.loc[0, "patient_id"])
    assert df.loc[1, "patient_id"] == "01"


def test_extract_dataset_quality_gated_preserves_ids(tmp_path):
    csv = _write_csv(tmp_path / "meta.csv", _canonical_rows(tmp_path, with_images=True))
    out = extract_dataset(csv, tmp_path / "features.csv", quality_gated=True)
    assert out["patient_id"].tolist() == IDS
    assert (out["quality_status"] == "PASS").all()
    written = read_canonical_csv(tmp_path / "features.csv")
    assert written["patient_id"].tolist() == IDS
    assert written["image_id"].tolist() == ["00", "01", "02"]


def test_extract_dataset_legacy_path_preserves_ids(tmp_path):
    csv = _write_csv(tmp_path / "meta.csv", _canonical_rows(tmp_path, with_images=True))
    out = extract_dataset(csv, tmp_path / "features.csv")
    assert out["patient_id"].tolist() == IDS
    assert out["feature_error"].isna().all()


def test_cli_features_preserves_ids(tmp_path, monkeypatch):
    csv = _write_csv(tmp_path / "meta.csv", _canonical_rows(tmp_path, with_images=True))
    out = tmp_path / "features.csv"
    _run_cli(monkeypatch, "features", "--metadata", str(csv), "--output", str(out), "--quality-gated")
    assert read_canonical_csv(out)["patient_id"].tolist() == IDS


def test_cli_canonicalize_preserves_mapped_source_ids(tmp_path, monkeypatch):
    raw = _write_csv(tmp_path / "raw.csv", [
        {"pid": pid, "img": f"0{k}", "acq": f"00{k}", "lab": f"000{k}",
         "file": f"img_{k}.png", "tsb": 5.0 + k}
        for k, pid in enumerate(IDS)
    ])
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text(yaml.safe_dump({"columns": {
        "patient_id": "pid", "image_id": "img", "acquisition_id": "acq",
        "reference_measurement_id": "lab", "image_path": "file", "target_value": "tsb",
    }}), encoding="utf-8")
    out = tmp_path / "canonical.csv"
    _run_cli(monkeypatch, "canonicalize", "--metadata", str(raw), "--mapping", str(mapping),
             "--dataset", "synthetic", "--biomarker", "bilirubin", "--unit", "mg/dL",
             "--output", str(out))
    df = read_canonical_csv(out)
    assert df["patient_id"].tolist() == IDS
    assert df["image_id"].tolist() == ["00", "01", "02"]
    assert df["acquisition_id"].tolist() == ["000", "001", "002"]
    assert df["reference_measurement_id"].tolist() == ["0000", "0001", "0002"]
    assert pd.api.types.is_numeric_dtype(df["target_value"])


def test_cli_split_keeps_distinct_patient_groups(tmp_path, monkeypatch):
    ids = IDS + [f"p{k:02d}" for k in range(17)]
    rows = []
    for pid in ids:
        for k in range(2):
            row = _canonical_rows(tmp_path, ids=[pid])[0]
            row["image_id"] = f"{pid}:{k}"
            # Distinct image content per row: split refuses cross-patient duplicates.
            image = tmp_path / f"split_{len(rows)}.png"
            _write_png(image, value=len(rows))
            row["image_path"] = str(image)
            rows.append(row)
    csv = _write_csv(tmp_path / "c.csv", rows)
    base = tmp_path / "splits" / "s"
    _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base))

    parts = {name: read_canonical_csv(f"{base}_bilirubin_{name}.csv")
             for name in ("train", "validation", "test")}
    groups = {name: set(df["patient_id"]) for name, df in parts.items()}
    assert set().union(*groups.values()) == set(ids)
    assert not (groups["train"] & groups["validation"])
    assert not (groups["train"] & groups["test"])
    assert not (groups["validation"] & groups["test"])
    assert sum(len(df) for df in parts.values()) == len(rows)


def test_cli_audit_counts_distinct_patients(tmp_path, monkeypatch):
    csv = _write_csv(tmp_path / "c.csv", _canonical_rows(tmp_path))
    out = tmp_path / "audit"
    # Images are absent, so the audit must still fail closed.
    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, "audit", "--metadata", str(csv), "--output", str(out))
    report = json.loads((out / "FINAL_DATA_AUDIT.json").read_text(encoding="utf-8"))
    assert report["patients"] == 3
    assert report["data_integrity_passed"] is False
    assert read_canonical_csv(out / "inventory.csv")["patient_id"].tolist() == IDS


def test_cli_optical_audit_preserves_ids(tmp_path, monkeypatch):
    csv = _write_csv(tmp_path / "c.csv", _canonical_rows(tmp_path, with_images=True))
    out = tmp_path / "optical.csv"
    _run_cli(monkeypatch, "optical-audit", "--metadata", str(csv), "--output", str(out))
    df = read_canonical_csv(out)
    assert df["patient_id"].tolist() == IDS
    assert df["image_id"].tolist() == ["00", "01", "02"]
    assert df["passed"].all()


def test_cli_physics_audit_preserves_ids(tmp_path, monkeypatch):
    csv = _write_csv(tmp_path / "c.csv", _canonical_rows(tmp_path))
    out = tmp_path / "physics.json"
    _run_cli(monkeypatch, "physics-audit", "--metadata", str(csv), "--output", str(out))
    report = json.loads(out.read_text(encoding="utf-8"))
    assert [r["patient_id"] for r in report["records_detail"]] == IDS


def test_cli_scientific_experiment_reads_ids_as_strings(tmp_path, monkeypatch):
    """Checks only how frozen partitions are read; no model is fitted."""
    import hashlib
    from smartbio import scientific_experiment as se

    captured = {}

    def fake_run(train, calibration, test, **kwargs):
        captured.update(train=train, calibration=calibration, test=test)
        raise ValueError("stopped before model fitting (test stub)")

    monkeypatch.setattr(se, "run_scientific_experiment", fake_run)
    paths, frames = {}, []
    for k, (name, pid) in enumerate(zip(("train", "calibration", "test"), IDS)):
        row = _canonical_rows(tmp_path, ids=[pid])[0]
        image = tmp_path / f"{name}.png"
        _write_png(image, value=100 + 10 * k)  # distinct content per partition
        row.update(image_path=str(image), image_id=f"0{k}", acquisition_id=f"00{k}",
                   reference_measurement_id=f"000{k}", linear_r_mean=0.1 * (k + 1))
        frames.append(row)
        paths[name] = _write_csv(tmp_path / f"{name}.csv", [row])
    canonical = _write_csv(tmp_path / "canonical.csv", frames)
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    record = {
        "biomarker": "bilirubin", "target_unit": "mg/dL",
        "dataset_name": "synthetic", "dataset_version": "v0",
        "dataset_source_and_license": "synthetic fixture; not real data",
        "canonical_table_sha256": sha(canonical),
        "development_partition_sha256": sha(paths["train"]),
        "calibration_partition_sha256": sha(paths["calibration"]),
        "frozen_test_partition_sha256": sha(paths["test"]),
        "roi_contract": "test fixture only", "ordered_feature_columns": ["linear_r_mean"],
        "preprocessing_and_quality_gate_version": "test",
        "model_and_hyperparameters": {"model": "ridge"},
        "calibration_artifact_identity": "none",
        "uncertainty_configuration": {"alpha": 0.1}, "random_seed": 42,
        "software_commit": "a" * 40, "environment_record": "test",
        "analysis_plan": "test only", "runtime_manifest_hash": "test",
    }
    record_path = tmp_path / "freeze.json"
    record_path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(SystemExit, match="stopped before model fitting"):
        _run_cli(monkeypatch, "scientific-experiment",
                 "--freeze-record", str(record_path), "--canonical", str(canonical),
                 "--train", str(paths["train"]), "--calibration", str(paths["calibration"]),
                 "--test", str(paths["test"]), "--dataset", "synthetic", "--dataset-version", "v0",
                 "--split-protocol", "patient", "--biomarker", "bilirubin", "--unit", "mg/dL",
                 "--features", "linear_r_mean", "--output", str(tmp_path / "exp.json"))
    assert captured["train"]["patient_id"].tolist() == ["0001"]
    assert captured["calibration"]["patient_id"].tolist() == ["01"]
    assert captured["test"]["patient_id"].tolist() == ["1"]
    # The three partitions stay patient-disjoint as exact strings.
    assert len({*captured["train"]["patient_id"], *captured["calibration"]["patient_id"],
                *captured["test"]["patient_id"]}) == 3


# --- Manifest CLI paths that read through ingestion.load_metadata_table -------

def _fingertip_manifest(tmp_path):
    return _write_csv(tmp_path / "fingertip.csv", [
        {"patient_id": pid, "video_path": f"missing_{k}.mp4", "hemoglobin_gdl": 11.0 + k,
         "reference_measurement_id": f"000{k}"}
        for k, pid in enumerate(IDS)
    ])


def test_cli_fingertip_preflight_counts_distinct_patients(tmp_path, monkeypatch):
    out = tmp_path / "preflight.json"
    # Fingertip preflight is fail-closed by design (no acquisition metadata).
    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, "fingertip-preflight", "--manifest", str(_fingertip_manifest(tmp_path)),
                 "--output", str(out))
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["patients"] == 3
    assert report["passed"] is False


def test_cli_fingertip_video_validate_preserves_ids(tmp_path, monkeypatch):
    out = tmp_path / "videos"
    # Videos are absent, so validation must still fail closed.
    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, "fingertip-video-validate", "--manifest", str(_fingertip_manifest(tmp_path)),
                 "--output", str(out))
    validation = json.loads((out / "validation.json").read_text(encoding="utf-8"))
    records = json.loads((out / "records.json").read_text(encoding="utf-8"))
    assert validation["unique_patients"] == 3
    assert [r["patient_id"] for r in records] == IDS


def test_cli_experimental_intake_keeps_ids_distinct(tmp_path, monkeypatch):
    rows = []
    for k, pid in enumerate(IDS):
        rows.append({
            "patient_id": pid, "image_id": pid, "image_path": f"missing_{k}.jpg",
            "source_dataset": "local", "biomarker": "hemoglobin", "target_value": 12.0 + k,
            "target_unit": "g/dL", "target_source": "lab", "reference_method": "CBC",
            "reference_measurement_id": pid, "reference_type": "laboratory",
            "roi_type": "conjunctiva", "device_model": "Device-A", "illumination": "flash",
            "acquisition_id": pid, "exposure_us": 10000, "iso": 100,
            "white_balance_mode": "locked", "working_distance_mm": 100,
            "incidence_angle_deg": 0, "image_width": 640, "image_height": 480,
            "roi_x0": 100, "roi_y0": 100, "roi_x1": 300, "roi_y1": 300,
        })
    manifest = _write_csv(tmp_path / "intake.csv", rows)
    out = tmp_path / "intake.json"
    # Assets are absent, so intake must still fail closed.
    with pytest.raises(SystemExit):
        _run_cli(monkeypatch, "experimental-intake", "--manifest", str(manifest),
                 "--data-root", str(tmp_path), "--output", str(out),
                 "--biomarker", "hemoglobin", "--unit", "g/dL")
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["n_unique_patients"] == 3
    # Default parsing would turn image_id "0001"/"01"/"1" into 1/1/1 (false duplicates).
    assert not any("Duplicate identity values in image_id" in e for e in report["errors"])
    assert any("asset does not exist" in e for e in report["errors"])
