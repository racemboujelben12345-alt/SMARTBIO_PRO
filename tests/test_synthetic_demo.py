"""End-to-end synthetic demo: labelling, freeze record, real CLI chain, reproducibility.

Everything here is generated in tmp_path. No real dataset is read.
"""
import ast
import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

from smartbio import synthetic_demo
from smartbio.frozen_protocol import validate_frozen_benchmark_record
from smartbio.optical_pipeline import OpticalPreprocessConfig
from smartbio.synthetic_demo import (
    DATA_ORIGIN, DATASET_NAME, build_freeze_record, generate_synthetic_dataset,
)

ROOT = Path(__file__).resolve().parents[1]
# The demo refuses an unclean working tree (tested below). For the other tests
# the git state is fixed, so they do not depend on the developer's checkout.
CLEAN_STATE = {"commit": "c" * 40, "clean": True, "modified_files": 0, "untracked_files": 0}


def _clean_git(monkeypatch, module=None):
    monkeypatch.setattr(synthetic_demo, "software_state", lambda repo: CLEAN_STATE)
    if module is not None:
        monkeypatch.setattr(module, "software_state", lambda repo: CLEAN_STATE)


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

def test_freeze_record_is_labelled_and_binds_the_files(tmp_path, monkeypatch):
    _clean_git(monkeypatch)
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
    assert record["software_tree_clean"] is True
    assert audit["data_origin"] == DATA_ORIGIN


def test_freeze_record_describes_only_the_gate_that_runs():
    """The record must name the optical ROI gate the features path applies, with
    its actual default thresholds, and must not claim the image quality gate."""
    description = synthetic_demo.preprocessing_description()
    optical = OpticalPreprocessConfig()
    assert "features --quality-gated" in description
    assert "optical ROI gate only" in description
    for field in ("low_code", "high_code", "min_valid_fraction", "clip_linear"):
        assert f"{field}={getattr(optical, field)}" in description, field
    assert "image quality gate (QualityGateConfig) not applied" in description
    assert "QualityGateConfig defaults" not in description
    assert "QualityGateConfig and" not in description


def test_quality_gated_feature_path_does_not_use_the_image_gate():
    """If the image quality gate is ever wired into the features path, the freeze
    record description above becomes wrong: this test fails to force its update."""
    package = ROOT / "src" / "smartbio"
    for module in ("features.py", "optical_pipeline.py"):
        tree = ast.parse((package / module).read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                imported.add(node.module or "")
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
        assert not {"quality", "quality.gate", "smartbio.quality", "smartbio.quality.gate",
                    "QualityGateConfig", "assess_image", "assess_paths"} & imported, module


# --- full chain through the real CLI -------------------------------------------------

@pytest.fixture(scope="module")
def demo_module():
    module = _demo_module()
    with pytest.MonkeyPatch.context() as patch:
        _clean_git(patch, module)
        yield module


@pytest.fixture(scope="module")
def demo_run(demo_module, tmp_path_factory):
    run_dir = tmp_path_factory.mktemp("demo") / "run"
    return demo_module, run_dir, demo_module.run_demo(run_dir)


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
        "data_origin_audit": DATA_ORIGIN, "data_origin_freeze_audit": DATA_ORIGIN,
        "data_origin_report": DATA_ORIGIN, "software_tree_clean": True,
    }
    assert manifest["checks"]["n_test_patients"] >= 9


def test_every_audit_output_derives_the_synthetic_label_from_its_rows(demo_run):
    _, run_dir, _ = demo_run
    data_audit = json.loads((run_dir / "audit" / "FINAL_DATA_AUDIT.json").read_text(encoding="utf-8"))
    freeze_audit = json.loads((run_dir / "freeze_audit.json").read_text(encoding="utf-8"))
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    assert data_audit["data_origin"] == DATA_ORIGIN
    assert data_audit["data_origin_detail"]["counts"] == {DATA_ORIGIN: data_audit["records"]}
    assert freeze_audit["data_origin"] == DATA_ORIGIN
    assert set(freeze_audit["data_origin_detail"]["sources"]) == {
        "canonical", "train", "calibration", "test"}
    assert report["data_origin"] == DATA_ORIGIN
    sources = report["data_origin_detail"]["sources"]
    assert sum(s["rows"] for s in sources.values()) == (
        report["n_train"] + report["n_calibration"] + report["n_test"])


def test_demo_refuses_an_unclean_working_tree_before_writing(tmp_path, monkeypatch):
    module = _demo_module()
    dirty = {**CLEAN_STATE, "clean": False, "untracked_files": 1}
    monkeypatch.setattr(module, "software_state", lambda repo: dirty)
    with pytest.raises(SystemExit, match="not clean"):
        module.run_demo(tmp_path / "run")
    assert not (tmp_path / "run").exists()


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
    # The record says "no channel gains": every feature row must be uncalibrated.
    assert (features["calibration_status"] == "uncalibrated").all()
    record = json.loads((run_dir / "freeze_record.json").read_text(encoding="utf-8"))
    assert record["preprocessing_and_quality_gate_version"] == (
        synthetic_demo.preprocessing_description())


def test_second_run_is_byte_identical(demo_run, tmp_path):
    # demo_run's module carries the fixed clean git state for the whole module.
    module, _, first = demo_run
    second = module.run_demo(tmp_path / "again")
    result = module.compare_runs(first, second)
    assert result["reproducible"], result["different"]
    assert result["artefacts_compared"] == 174
    assert not any(name.startswith("logs/") for name in first["artefact_sha256"])
    assert result["logs_informational"]["compared"] == 5


def test_compare_runs_reports_a_difference():
    module = _demo_module()
    a = {"artefact_sha256": {"report.json": "1", "x.csv": "2", "demo_manifest.json": "3"},
         "log_sha256": {"logs/a.log": "1"}}
    b = {"artefact_sha256": {"report.json": "9", "x.csv": "2", "demo_manifest.json": "4"},
         "log_sha256": {"logs/a.log": "2"}}
    result = module.compare_runs(a, b)
    assert {k: result[k] for k in ("artefacts_compared", "identical", "different",
                                   "reproducible")} == {
        "artefacts_compared": 2, "identical": 1, "different": ["report.json"],
        "reproducible": False}
    assert result["logs_informational"]["different"] == ["logs/a.log"]


def test_a_log_difference_never_sets_the_verdict():
    module = _demo_module()
    a = {"artefact_sha256": {"x.csv": "2"}, "log_sha256": {"logs/a.log": "1"}}
    b = {"artefact_sha256": {"x.csv": "2"}, "log_sha256": {"logs/a.log": "2"}}
    result = module.compare_runs(a, b)
    assert result["reproducible"] is True
    assert result["logs_informational"]["different"] == ["logs/a.log"]


def test_demo_refuses_an_existing_output(tmp_path):
    module = _demo_module()
    existing = tmp_path / "exists"
    existing.mkdir()
    with pytest.raises(SystemExit):
        module.main(["--output", str(existing)])
