import hashlib
import json

import pandas as pd

from smartbio.frozen_protocol import validate_frozen_benchmark_record


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _fixture(tmp_path):
    canonical = tmp_path / "canonical.csv"
    pd.DataFrame({
        "patient_id": ["p1", "p2", "p3", "p4"],
        "acquisition_id": ["a1", "a2", "a3", "a4"],
        "image_id": ["i1", "i2", "i3", "i4"],
        "biomarker": ["hemoglobin"] * 4,
        "target_unit": ["g/dL"] * 4,
        "target_value": [12.0, 13.0, 14.0, 15.0],
    }).to_csv(canonical, index=False)
    frames = {
        "train": pd.DataFrame({
            "patient_id": ["p1", "p2"], "acquisition_id": ["a1", "a2"],
            "image_id": ["i1", "i2"], "biomarker": ["hemoglobin"] * 2,
            "target_unit": ["g/dL"] * 2, "target_value": [12.0, 13.0],
        }),
        "calibration": pd.DataFrame({
            "patient_id": ["p3"], "acquisition_id": ["a3"],
            "image_id": ["i3"], "biomarker": ["hemoglobin"],
            "target_unit": ["g/dL"], "target_value": [14.0],
        }),
        "test": pd.DataFrame({
            "patient_id": ["p4"], "acquisition_id": ["a4"],
            "image_id": ["i4"], "biomarker": ["hemoglobin"],
            "target_unit": ["g/dL"], "target_value": [15.0],
        }),
    }
    paths = {}
    for name, frame in frames.items():
        paths[name] = tmp_path / f"{name}.csv"
        frame.to_csv(paths[name], index=False)
    record = {
        "biomarker": "hemoglobin", "target_unit": "g/dL",
        "dataset_name": "synthetic-test-only", "dataset_version": "1",
        "dataset_source_and_license": "synthetic fixture; not real data",
        "canonical_table_sha256": _sha(canonical),
        "development_partition_sha256": _sha(paths["train"]),
        "calibration_partition_sha256": _sha(paths["calibration"]),
        "frozen_test_partition_sha256": _sha(paths["test"]),
        "roi_contract": "test fixture only", "ordered_feature_columns": ["feature_1"],
        "preprocessing_and_quality_gate_version": "test",
        "model_and_hyperparameters": {"model": "ridge"},
        "calibration_artifact_identity": "synthetic-calibration",
        "uncertainty_configuration": {"alpha": 0.1}, "random_seed": 42,
        "software_commit": "a" * 40, "environment_record": "test environment",
        "analysis_plan": "test only", "runtime_manifest_hash": "test-runtime-hash",
    }
    return canonical, paths, record


def _audit(canonical, paths, record):
    return validate_frozen_benchmark_record(
        record, canonical_path=canonical, partition_paths=paths
    )


def _refresh_partition_hash(paths, record, name):
    field = {
        "train": "development_partition_sha256",
        "calibration": "calibration_partition_sha256",
        "test": "frozen_test_partition_sha256",
    }[name]
    record[field] = _sha(paths[name])


def test_freeze_audit_passes_for_disjoint_hash_matched_partitions(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    result = _audit(canonical, paths, record)
    assert result["valid"]
    assert result["benchmark_status"] == "NOT_RUN"
    assert result["execution_enabled"] is False


def test_freeze_audit_fails_on_patient_acquisition_and_image_leakage(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    test = pd.read_csv(paths["test"])
    test.loc[0, ["patient_id", "acquisition_id", "image_id"]] = ["p1", "a1", "i1"]
    test.to_csv(paths["test"], index=False)
    _refresh_partition_hash(paths, record, "test")
    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("patient_id overlap" in error for error in result["errors"])
    assert any("acquisition_id overlap" in error for error in result["errors"])
    assert any("image_id overlap" in error for error in result["errors"])


def test_freeze_audit_fails_when_partition_hash_changes(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    with paths["train"].open("a", encoding="utf-8") as stream:
        stream.write("\n")
    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("SHA-256 does not match" in error for error in result["errors"])


def test_freeze_audit_fails_on_missing_identity_and_wrong_unit(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    record["target_unit"] = "mmol/L"
    train = pd.read_csv(paths["train"]).drop(columns=["acquisition_id"])
    train.to_csv(paths["train"], index=False)
    _refresh_partition_hash(paths, record, "train")
    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("Unit mismatch" in error for error in result["errors"])
    assert any("missing required identity/target columns" in error for error in result["errors"])


def test_freeze_audit_fails_when_partition_image_is_absent_from_canonical(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    train = pd.read_csv(paths["train"])
    train.loc[0, "image_id"] = "not-in-canonical"
    train.to_csv(paths["train"], index=False)
    _refresh_partition_hash(paths, record, "train")
    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("absent from the canonical table" in error for error in result["errors"])


def test_freeze_audit_fails_when_partition_identity_or_target_disagrees(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    train = pd.read_csv(paths["train"])
    train.loc[0, "patient_id"] = "wrong-patient"
    train.loc[1, "target_value"] = 99.0
    train.to_csv(paths["train"], index=False)
    _refresh_partition_hash(paths, record, "train")
    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("patient_id values do not match" in error for error in result["errors"])
    assert any("target_value values do not match" in error for error in result["errors"])


def test_freeze_audit_fails_when_canonical_image_id_is_duplicated(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    original = pd.read_csv(canonical)
    pd.concat([original, original.iloc[[0]]], ignore_index=True).to_csv(
        canonical, index=False
    )
    record["canonical_table_sha256"] = _sha(canonical)
    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("Canonical table contains duplicate image_id" in error for error in result["errors"])


def test_freeze_audit_fails_when_partition_target_value_is_missing(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    train = pd.read_csv(paths["train"]).drop(columns=["target_value"])
    train.to_csv(paths["train"], index=False)
    _refresh_partition_hash(paths, record, "train")
    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("target_value" in error for error in result["errors"])


def test_freeze_audit_fails_when_canonical_acquisition_id_is_missing(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    source = pd.read_csv(canonical).drop(columns=["acquisition_id"])
    source.to_csv(canonical, index=False)
    record["canonical_table_sha256"] = _sha(canonical)
    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("acquisition_id" in error for error in result["errors"])



def test_freeze_audit_preserves_leading_zeroes_in_identity_values(tmp_path):
    canonical, paths, record = _fixture(tmp_path)
    source = pd.read_csv(canonical, dtype={"image_id": "string"})
    source.loc[0, "image_id"] = "001"
    source.to_csv(canonical, index=False)
    record["canonical_table_sha256"] = _sha(canonical)

    train = pd.read_csv(paths["train"], dtype={"image_id": "string"})
    train.loc[0, "image_id"] = "1"
    train.to_csv(paths["train"], index=False)
    _refresh_partition_hash(paths, record, "train")

    result = _audit(canonical, paths, record)
    assert not result["valid"]
    assert any("image_id values absent from the canonical table" in error for error in result["errors"])



def test_freeze_audit_rejects_non_finite_required_metadata(tmp_path):
    import numpy as np

    for invalid_value in (float("nan"), float("inf"), float("-inf"), np.float64("inf")):
        canonical, paths, record = _fixture(tmp_path)
        record["runtime_manifest_hash"] = invalid_value
        result = _audit(canonical, paths, record)
        assert not result["valid"]
        assert any("runtime_manifest_hash" in error for error in result["errors"])
