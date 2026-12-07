"""End-to-end synthetic demo: labelling, freeze record, real CLI chain, reproducibility.

Everything here is generated in tmp_path. No real dataset is read.
"""
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

from smartbio.frozen_protocol import validate_frozen_benchmark_record
from smartbio.synthetic_demo import (
    DATA_ORIGIN, DATASET_NAME, build_freeze_record, generate_synthetic_dataset,
)

ROOT = Path(__file__).resolve().parents[1]


def _demo_module():
    spec = importlib.util.spec_from_file_location("synthetic_e2e_demo",
                                                  ROOT / "scripts" / "synthetic_e2e_demo.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- generator ---------------------------------------------------------------

def test_every_row_is_labelled_synthetic(tmp_path):
    frame = pd.read_csv(generate_synthetic_dataset(tmp_path / "d"))
    assert (frame["data_origin"] == DATA_ORIGIN).all()
    assert (frame["source_dataset"] == DATASET_NAME).all()
    assert "NOT-REAL" in DATASET_NAME
    for column in ("target_source", "reference_method", "device_model"):
        assert frame[column].str.contains("SYNTHETIC").all(), column
    assert frame["patient_id"].str.startswith("SYN-").all()


def test_generation_is_byte_identical_and_path_independent(tmp_path):
    first = generate_synthetic_dataset(tmp_path / "a")
    second = generate_synthetic_dataset(tmp_path / "b")
    assert first.read_bytes() == second.read_bytes()
    images_a = sorted((tmp_path / "a" / "images").iterdir())
    images_b = sorted((tmp_path / "b" / "images").iterdir())
    assert [p.read_bytes() for p in images_a] == [p.read_bytes() for p in images_b]


def test_generator_refuses_a_calibration_set_too_small(tmp_path):
    with pytest.raises(ValueError, match=">= 60"):
        generate_synthetic_dataset(tmp_path / "d", n_patients=20)


def test_generator_never_overwrites(tmp_path):
    generate_synthetic_dataset(tmp_path / "d")
    with pytest.raises(FileExistsError):
        generate_synthetic_dataset(tmp_path / "d")


# --- freeze record ---------------------------------------------------------------

def test_freeze_record_is_labelled_and_binds_the_files(tmp_path):
    canonical = generate_synthetic_dataset(tmp_path / "d")
    frame = pd.read_csv(canonical, dtype={"patient_id": "string"})
    patients = sorted(frame["patient_id"].unique())
    partitions = {}
    for name, chosen in (("train", patients[:50]), ("calibration", patients[50:65]),
                         ("test", patients[65:])):
        partitions[name] = tmp_path / f"{name}.csv"
        frame[frame["patient_id"].isin(chosen)].to_csv(partitions[name], index=False)
    record = build_freeze_record(canonical, partitions, repo=ROOT, bootstrap=10, permutations=10)
    assert record["data_origin"] == DATA_ORIGIN
    for field in ("dataset_source_and_license", "roi_contract", "analysis_plan", "synthetic_notice"):
        assert "SYNTHETIC" in record[field], field
    assert record["covariate_baseline"] == {"covariate_columns": [], "covariate_provenance": {}}
    audit = validate_frozen_benchmark_record(record, canonical_path=canonical,
                                             partition_paths=partitions)
    assert audit["valid"], audit["errors"]


# --- full chain through the real CLI -------------------------------------------------

@pytest.fixture(scope="module")
def demo_run(tmp_path_factory):
    module = _demo_module()
    run_dir = tmp_path_factory.mktemp("demo") / "run"
    return module, run_dir, module.run_demo(run_dir)


def test_full_chain_runs_and_is_freeze_verified(demo_run):
    _, run_dir, manifest = demo_run
    assert manifest["data_origin"] == DATA_ORIGIN
    assert [s["step"] for s in manifest["steps"]] == [
        "generate", "audit", "features", "split", "freeze_record", "freeze_audit",
        "scientific_experiment"]
    assert manifest["checks"] == {
        "freeze_audit_valid": True, "report_freeze_verified": True,
        "baseline_freeze_verified": True, "image_content_check": "PASS",
        "n_test_patients": manifest["checks"]["n_test_patients"],
    }
    assert manifest["checks"]["n_test_patients"] >= 9


def test_report_is_patient_level_and_names_the_synthetic_dataset(demo_run):
    _, run_dir, _ = demo_run
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    assert report["dataset"] == DATASET_NAME
    assert report["analysis_unit"] == "patient"
    assert report["uncertainty"]["unit"] == "patient"
    assert report["covariate_baseline"]["intercept_only"] is True


def test_partitions_are_patient_disjoint(demo_run):
    _, run_dir, _ = demo_run
    patients = [set(pd.read_csv(p, dtype={"patient_id": "string"})["patient_id"])
                for p in sorted((run_dir / "split").glob("*.csv"))]
    assert len(patients) == 3
    assert not (patients[0] & patients[1] or patients[0] & patients[2] or patients[1] & patients[2])


def test_quality_and_quantitative_gates_pass_unchanged(demo_run):
    _, run_dir, _ = demo_run
    audit = json.loads((run_dir / "audit" / "FINAL_DATA_AUDIT.json").read_text(encoding="utf-8"))
    assert audit["data_integrity_passed"] is True
    assert audit["quantitative_eligibility_passed"] is True
    assert audit["benchmark_status"] == "NOT_RUN"
    features = pd.read_csv(run_dir / "features.csv")
    assert (features["quality_status"] == "PASS").all()


def test_second_run_is_byte_identical(demo_run, tmp_path):
    module, _, first = demo_run
    second = module.run_demo(tmp_path / "again")
    result = module.compare_runs(first, second)
    assert result["reproducible"], result["different"]
    assert result["artefacts_compared"] > 100


def test_compare_runs_reports_a_difference():
    module = _demo_module()
    a = {"artefact_sha256": {"report.json": "1", "x.csv": "2", "demo_manifest.json": "3"}}
    b = {"artefact_sha256": {"report.json": "9", "x.csv": "2", "demo_manifest.json": "4"}}
    result = module.compare_runs(a, b)
    assert result == {"artefacts_compared": 2, "identical": 1,
                      "different": ["report.json"], "reproducible": False}


def test_demo_refuses_an_existing_output(tmp_path):
    module = _demo_module()
    existing = tmp_path / "exists"
    existing.mkdir()
    with pytest.raises(SystemExit):
        module.main(["--output", str(existing)])
