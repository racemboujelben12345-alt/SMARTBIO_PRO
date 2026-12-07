"""W4: an experiment runs only on frozen, hash-verified, content-disjoint partitions.

All data here are small synthetic fixtures written to tmp_path; no real dataset
is read. Refusal tests install a model factory that fails if it is ever called,
proving that no model is fitted when a guard trips.
"""
import hashlib
import json
import sys

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from smartbio import cli
from smartbio import scientific_experiment as se
from smartbio.provenance_audit import audit_partition_image_content
from smartbio.scientific_experiment import (
    ScientificExperimentConfig,
    run_frozen_scientific_experiment,
    run_scientific_experiment,
)

# Calibration needs >= 9 patients at alpha=0.1 (patient-level split conformal).
SPLITS = {"train": (0, 12), "calibration": (12, 10), "test": (22, 10)}


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _png(path, seed):
    rng = np.random.default_rng(seed)
    Image.fromarray(rng.integers(0, 256, (24, 24, 3), dtype=np.uint8)).save(path)


def _rows(tmp_path, start, n):
    rows = []
    for i in range(start, start + n):
        image = tmp_path / "images" / f"img{i}.png"
        image.parent.mkdir(exist_ok=True)
        _png(image, seed=i)
        rows.append({
            "patient_id": f"p{i}", "image_id": f"img{i}", "acquisition_id": f"acq{i}",
            "image_path": str(image),
            "biomarker": "hemoglobin", "target_value": 10.0 + 0.12 * i, "target_unit": "g/dL",
            "target_source": "lab", "reference_method": "CBC",
            "reference_measurement_id": f"ref{i}", "reference_type": "laboratory",
            "device_model": "PhoneA", "exposure_us": 10000, "iso": 100,
            "white_balance_mode": "locked", "working_distance_mm": 50.0,
            "incidence_angle_deg": 0.0, "illumination": "flash",
            "roi_type": "conjunctiva", "roi_x0": 10, "roi_y0": 10, "roi_x1": 100, "roi_y1": 100,
            "image_width": 200, "image_height": 200,
            "quality_status": "PASS", "calibration_status": "uncalibrated", "calibration_id": None,
            "f1": 0.20 + 0.02 * i, "f2": 0.40 + 0.01 * i, "f3": 0.30 + 0.015 * i,
        })
    return pd.DataFrame(rows)


def _config(**overrides):
    values = dict(
        dataset="synthetic-engine-test", dataset_version="1",
        split_protocol="patient-level-train-calibration-frozen-test",
        biomarker="hemoglobin", unit="g/dL", feature_columns=("f1", "f2", "f3"),
        model="ridge", calibration_id="none", alpha=0.10, random_seed=42,
    )
    values.update(overrides)
    return ScientificExperimentConfig(**values)


def _write_record(tmp_path, canonical, paths, **overrides):
    record = {
        "biomarker": "hemoglobin", "target_unit": "g/dL",
        "dataset_name": "synthetic-engine-test", "dataset_version": "1",
        "dataset_source_and_license": "synthetic fixture; not real data",
        "canonical_table_sha256": _sha(canonical),
        "development_partition_sha256": _sha(paths["train"]),
        "calibration_partition_sha256": _sha(paths["calibration"]),
        "frozen_test_partition_sha256": _sha(paths["test"]),
        "roi_contract": "test fixture only", "ordered_feature_columns": ["f1", "f2", "f3"],
        "preprocessing_and_quality_gate_version": "test",
        "model_and_hyperparameters": {"model": "ridge"},
        "calibration_artifact_identity": "synthetic-calibration",
        "uncertainty_configuration": {"alpha": 0.1}, "random_seed": 42,
        "software_commit": "a" * 40, "environment_record": "test environment",
        "analysis_plan": "test only", "runtime_manifest_hash": "test-runtime-hash",
    }
    record.update(overrides)
    path = tmp_path / "freeze_record.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return record, path


def _frozen(tmp_path, mutate=None):
    """Write partitions + canonical table; optionally mutate frames before freezing."""
    frames = {name: _rows(tmp_path, *span) for name, span in SPLITS.items()}
    if mutate:
        mutate(frames)
    paths = {}
    for name, frame in frames.items():
        paths[name] = tmp_path / f"{name}.csv"
        frame.to_csv(paths[name], index=False)
    canonical = tmp_path / "canonical.csv"
    pd.concat(frames.values(), ignore_index=True).to_csv(canonical, index=False)
    record, record_path = _write_record(tmp_path, canonical, paths)
    return canonical, paths, record, record_path


def _run(canonical, paths, record, config=None):
    return run_frozen_scientific_experiment(
        record, canonical_path=canonical, partition_paths=paths,
        config=config or _config(), n_bootstrap=200, n_permutations=200,
    )


@pytest.fixture
def no_fit(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("a model was built although a guard should have refused")
    monkeypatch.setattr(se, "make_baselines", forbidden)


# --- happy path -----------------------------------------------------------

def test_frozen_experiment_runs_and_is_marked_verified(tmp_path):
    canonical, paths, record, _ = _frozen(tmp_path)
    report = _run(canonical, paths, record)
    assert report.freeze_verified is True
    check = report.image_content_check
    assert check["status"] == "PASS"
    assert check["images_hashed"] == 32
    assert len(check["image_content_manifest_sha256"]) == 64
    assert report.to_dict()["freeze_verified"] is True


def test_unverified_core_run_is_identifiable(tmp_path):
    frames = {name: _rows(tmp_path, *span) for name, span in SPLITS.items()}
    report = run_scientific_experiment(
        frames["train"], frames["calibration"], frames["test"],
        config=_config(), n_bootstrap=200, n_permutations=200,
    )
    assert report.freeze_verified is False
    assert report.to_dict()["image_content_check"] is None


def test_refuses_content_repeated_within_one_patient(tmp_path, no_fit):
    """W2: split deduplicates within-patient repeats; any left are refused."""
    def repeat(frames):
        extra = frames["train"].iloc[[0]].copy()
        extra["image_id"] = "img0-copy"
        extra["acquisition_id"] = "acq0-copy"
        frames["train"] = pd.concat([frames["train"], extra], ignore_index=True)
    canonical, paths, record, _ = _frozen(tmp_path, repeat)
    with pytest.raises(ValueError, match="repeated within one patient"):
        _run(canonical, paths, record)


# --- freeze audit and hash binding -----------------------------------------

def test_refuses_when_freeze_audit_fails(tmp_path, no_fit):
    canonical, paths, record, _ = _frozen(tmp_path)
    record["software_commit"] = ""
    with pytest.raises(ValueError, match="Freeze audit failed"):
        _run(canonical, paths, record)


def test_refuses_partition_modified_after_freeze(tmp_path, no_fit):
    canonical, paths, record, _ = _frozen(tmp_path)
    frame = pd.read_csv(paths["test"])
    frame.loc[0, "f1"] = 99.0
    frame.to_csv(paths["test"], index=False)
    with pytest.raises(ValueError, match="SHA-256 does not match"):
        _run(canonical, paths, record)


def test_parses_only_the_bytes_whose_hash_was_frozen(tmp_path, monkeypatch, no_fit):
    """A file swapped between the freeze audit and the read is refused."""
    canonical, paths, record, _ = _frozen(tmp_path)
    real_audit = se.validate_frozen_benchmark_record

    def audit_then_swap(*args, **kwargs):
        result = real_audit(*args, **kwargs)
        with paths["train"].open("a", encoding="utf-8") as stream:
            stream.write("\n")
        return result

    monkeypatch.setattr(se, "validate_frozen_benchmark_record", audit_then_swap)
    with pytest.raises(ValueError, match="train partition changed after the freeze audit"):
        _run(canonical, paths, record)


@pytest.mark.parametrize("config_change,record_change,message", [
    ({"feature_columns": ("f2", "f1", "f3")}, {}, "feature columns"),
    ({"feature_columns": ("f1", "f2")}, {}, "feature columns"),
    ({"model": "lasso"}, {}, "model differs"),
    ({"alpha": 0.2}, {}, "alpha differs"),
    ({"random_seed": 7}, {}, "random_seed differs"),
    ({"dataset_version": "2"}, {}, "dataset_version differs"),
    ({"dataset": "other"}, {}, "dataset differs"),
    ({"max_interval_width": 3.0}, {}, "max_interval_width differs"),
    ({}, {"model_and_hyperparameters": "ridge"}, "'model' key"),
    ({}, {"uncertainty_configuration": "alpha=0.1"}, "'alpha' key"),
    ({}, {"random_seed": True}, "random_seed differs"),
])
def test_refuses_configuration_not_matching_freeze_record(
    tmp_path, no_fit, config_change, record_change, message
):
    canonical, paths, record, _ = _frozen(tmp_path)
    record.update(record_change)
    with pytest.raises(ValueError, match=message):
        _run(canonical, paths, record, _config(**config_change))


def test_frozen_max_interval_width_must_match(tmp_path):
    canonical, paths, record, _ = _frozen(tmp_path)
    record["uncertainty_configuration"] = {"alpha": 0.1, "max_interval_width": 3.0}
    report = _run(canonical, paths, record, _config(max_interval_width=3.0))
    assert report.max_interval_width == 3.0


# --- image content ---------------------------------------------------------

def test_refuses_same_image_bytes_across_partitions(tmp_path, no_fit):
    def leak(frames):
        # Test patient p22 points at train patient p0's image file.
        frames["test"].loc[0, "image_path"] = frames["train"].loc[0, "image_path"]
    canonical, paths, record, _ = _frozen(tmp_path, leak)
    with pytest.raises(ValueError, match="more than one partition") as info:
        _run(canonical, paths, record)
    assert "p0" not in str(info.value) and "p22" not in str(info.value)


def test_refuses_copied_image_file_across_partitions(tmp_path, no_fit):
    """Different path, same bytes: the check is on content, not on names."""
    def leak(frames):
        source = frames["train"].loc[0, "image_path"]
        copy = tmp_path / "images" / "renamed_copy.png"
        copy.write_bytes(open(source, "rb").read())
        frames["test"].loc[0, "image_path"] = str(copy)
    canonical, paths, record, _ = _frozen(tmp_path, leak)
    with pytest.raises(ValueError, match="more than one partition"):
        _run(canonical, paths, record)


def test_refuses_cross_patient_duplicate_inside_a_partition(tmp_path, no_fit):
    def conflict(frames):
        frames["train"].loc[1, "image_path"] = frames["train"].loc[0, "image_path"]
    canonical, paths, record, _ = _frozen(tmp_path, conflict)
    with pytest.raises(ValueError, match="more than one patient inside a partition"):
        _run(canonical, paths, record)


def test_refuses_missing_image_file(tmp_path, no_fit):
    def missing(frames):
        frames["calibration"].loc[0, "image_path"] = str(tmp_path / "absent.png")
    canonical, paths, record, _ = _frozen(tmp_path, missing)
    with pytest.raises(ValueError, match="1 image file\\(s\\) are missing or unreadable"):
        _run(canonical, paths, record)


def test_refuses_partition_without_image_path(tmp_path, no_fit):
    def drop(frames):
        frames["test"] = frames["test"].drop(columns=["image_path"])
    canonical, paths, record, _ = _frozen(tmp_path, drop)
    with pytest.raises(ValueError, match="image_path"):
        _run(canonical, paths, record)


def test_image_content_manifest_hash_is_deterministic_and_content_sensitive(tmp_path):
    frames = {"a": _rows(tmp_path, 0, 3), "b": _rows(tmp_path, 3, 3)}
    first = audit_partition_image_content(frames)
    assert audit_partition_image_content(frames) == first
    _png(tmp_path / "images" / "img4.png", seed=999)
    assert audit_partition_image_content(frames)["image_content_manifest_sha256"] != \
        first["image_content_manifest_sha256"]


# --- CLI integration ---------------------------------------------------------

def _cli(monkeypatch, argv):
    monkeypatch.setattr(sys, "argv", ["smartbio", *argv])
    cli.main()


def _cli_args(canonical, paths, record_path, output, **extra):
    args = [
        "scientific-experiment",
        "--freeze-record", str(record_path), "--canonical", str(canonical),
        "--train", str(paths["train"]), "--calibration", str(paths["calibration"]),
        "--test", str(paths["test"]),
        "--dataset", "synthetic-engine-test", "--dataset-version", "1",
        "--split-protocol", "patient-level-train-calibration-frozen-test",
        "--biomarker", "hemoglobin", "--unit", "g/dL", "--features", "f1,f2,f3",
        "--model", "ridge", "--alpha", "0.1", "--seed", "42",
        "--bootstrap", "200", "--permutations", "200", "--output", str(output),
    ]
    for flag, value in extra.items():
        args[args.index(f"--{flag}") + 1] = value
    return args


def test_cli_requires_freeze_record(tmp_path, monkeypatch, capsys):
    canonical, paths, _, record_path = _frozen(tmp_path)
    args = _cli_args(canonical, paths, record_path, tmp_path / "out.json")
    i = args.index("--freeze-record")
    del args[i:i + 2]
    with pytest.raises(SystemExit):
        _cli(monkeypatch, args)
    assert "--freeze-record" in capsys.readouterr().err


def test_cli_runs_frozen_experiment_end_to_end(tmp_path, monkeypatch):
    canonical, paths, _, record_path = _frozen(tmp_path)
    output = tmp_path / "out.json"
    _cli(monkeypatch, _cli_args(canonical, paths, record_path, output))
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["freeze_verified"] is True
    assert report["image_content_check"]["status"] == "PASS"


def test_cli_refuses_partition_modified_after_freeze(tmp_path, monkeypatch, no_fit):
    canonical, paths, _, record_path = _frozen(tmp_path)
    with paths["calibration"].open("a", encoding="utf-8") as stream:
        stream.write("\n")
    output = tmp_path / "out.json"
    with pytest.raises(SystemExit, match="SCIENTIFIC EXPERIMENT FAILED: Freeze audit failed"):
        _cli(monkeypatch, _cli_args(canonical, paths, record_path, output))
    assert not output.exists()


def test_cli_refuses_features_chosen_after_freeze(tmp_path, monkeypatch, no_fit):
    canonical, paths, _, record_path = _frozen(tmp_path)
    output = tmp_path / "out.json"
    with pytest.raises(SystemExit, match="does not match the freeze record"):
        _cli(monkeypatch, _cli_args(canonical, paths, record_path, output, features="f1,f2"))
    assert not output.exists()
