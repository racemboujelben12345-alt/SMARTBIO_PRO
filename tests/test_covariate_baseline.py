"""W3: covariate-only baseline beside the optical model.

Synthetic fixtures only (tmp_path); no real dataset is read and no real model
result is produced. Refusal tests install a model factory that fails if called,
proving that no model is fitted when a covariate guard trips.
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
from smartbio.covariate_baseline import (
    INTERCEPT_ONLY_MODEL,
    CovariateBaselineSpec,
    covariate_matrix,
    covariate_name_errors,
    covariate_value_errors,
    paired_patient_comparison,
    parse_covariate_baseline,
)
from smartbio.frozen_protocol import validate_frozen_benchmark_record
from smartbio.scientific_experiment import (
    ScientificExperimentConfig,
    run_frozen_scientific_experiment,
)

# Patients per partition; every patient has IMAGES images (patient-level aggregation).
SPLITS = {"train": (0, 12), "calibration": (12, 10), "test": (22, 10)}
IMAGES = 2
COVARIATES = {"cov_age": "synthetic; days; recorded before imaging",
              "cov_weight": "synthetic; grams; birth weight"}


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rows(tmp_path, start, n, optical_seed=0):
    rng = np.random.default_rng(1000 + optical_seed)
    rows = []
    for p in range(start, start + n):
        for k in range(IMAGES):
            image = tmp_path / "images" / f"p{p}_{k}.png"
            image.parent.mkdir(parents=True, exist_ok=True)
            if not image.exists():
                pixels = np.random.default_rng(10 * p + k).integers(0, 256, (24, 24, 3), dtype=np.uint8)
                Image.fromarray(pixels).save(image)
            rows.append({
                "patient_id": f"p{p}", "image_id": f"p{p}_{k}", "acquisition_id": f"acq{p}_{k}",
                "image_path": str(image),
                "biomarker": "hemoglobin", "target_value": 10.0 + 0.12 * p, "target_unit": "g/dL",
                "target_source": "lab", "reference_method": "CBC",
                "reference_measurement_id": f"ref{p}", "reference_type": "laboratory",
                "device_model": "PhoneA", "exposure_us": 10000, "iso": 100,
                "white_balance_mode": "locked", "working_distance_mm": 50.0,
                "incidence_angle_deg": 0.0, "illumination": "flash",
                "roi_type": "conjunctiva", "roi_x0": 10, "roi_y0": 10, "roi_x1": 100, "roi_y1": 100,
                "image_width": 200, "image_height": 200,
                "quality_status": "PASS", "calibration_status": "uncalibrated", "calibration_id": None,
                "f1": 0.20 + 0.02 * p + rng.normal(0, 0.01),
                "f2": 0.40 + 0.01 * p + rng.normal(0, 0.01),
                "f3": 0.30 + 0.015 * p + rng.normal(0, 0.01),
                # Patient-level covariates (constant across the patient's images).
                "cov_age": float((p * 7) % 11),
                "cov_weight": 2500.0 + 40.0 * p,
            })
    return pd.DataFrame(rows)


def _config(**overrides):
    values = dict(
        dataset="synthetic-w3", dataset_version="1",
        split_protocol="patient-level-train-calibration-frozen-test",
        biomarker="hemoglobin", unit="g/dL", feature_columns=("f1", "f2", "f3"),
        model="ridge", calibration_id="none", alpha=0.10, random_seed=42,
        covariate_columns=tuple(COVARIATES),
    )
    values.update(overrides)
    return ScientificExperimentConfig(**values)


def _baseline_block(columns=tuple(COVARIATES), provenance=None):
    provenance = COVARIATES if provenance is None else provenance
    return {"covariate_columns": list(columns),
            "covariate_provenance": {c: provenance[c] for c in columns}}


def _frozen(tmp_path, *, mutate=None, optical_seed=0, baseline="default"):
    frames = {name: _rows(tmp_path, *span, optical_seed=optical_seed) for name, span in SPLITS.items()}
    if mutate:
        mutate(frames)
    paths = {}
    for name, frame in frames.items():
        paths[name] = tmp_path / f"{name}.csv"
        frame.to_csv(paths[name], index=False)
    canonical = tmp_path / "canonical.csv"
    pd.concat(frames.values(), ignore_index=True).to_csv(canonical, index=False)
    record = {
        "biomarker": "hemoglobin", "target_unit": "g/dL",
        "dataset_name": "synthetic-w3", "dataset_version": "1",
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
    if baseline == "default":
        record["covariate_baseline"] = _baseline_block()
    elif baseline is not None:
        record["covariate_baseline"] = baseline
    return canonical, paths, record, frames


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


# --- end to end -------------------------------------------------------------------

def test_baseline_is_evaluated_on_the_same_frozen_patients(tmp_path):
    canonical, paths, record, frames = _frozen(tmp_path)
    report = _run(canonical, paths, record)
    assert report.freeze_verified is True
    base = report.covariate_baseline
    assert base["status"] == "evaluated"
    assert base["covariate_columns"] == ["cov_age", "cov_weight"]
    assert base["covariate_provenance"] == COVARIATES
    assert base["provenance_verified_by_software"] is False
    assert base["model"] == "ridge"  # same model family as the optical model
    assert base["n_test_patients"] == report.n_test_patients == 10
    assert base["manifest_hash"] != report.manifest_hash
    assert base["uncertainty"]["unit"] == "patient"
    assert base["uncertainty"]["calibration_n"] == report.uncertainty["calibration_n"] == 10
    comparison = base["paired_comparison"]
    assert comparison["n_patients"] == 10 and comparison["analysis_unit"] == "patient"
    assert comparison["ci_lower"] <= comparison["mean_difference"] <= comparison["ci_upper"]
    # The comparison records the experiment's seed and the interval method it used.
    assert comparison["random_seed"] == 42
    assert comparison["confidence_interval_method"] == "percentile"
    assert comparison["n_bootstrap"] == 200
    assert report.to_dict()["covariate_baseline"] == base


def test_baseline_cannot_see_optical_features(tmp_path):
    """Changing every optical feature value changes the optical model, never the baseline."""
    a = _run(*_frozen(tmp_path / "a", optical_seed=0)[:3])
    b = _run(*_frozen(tmp_path / "b", optical_seed=99)[:3])
    assert a.test_metrics != b.test_metrics
    for key in ("test_metrics", "cluster_ci", "uncertainty", "abstained_test"):
        assert a.covariate_baseline[key] == b.covariate_baseline[key]


def test_baseline_uses_its_covariates(tmp_path):
    def shift(frames):
        for frame in frames.values():
            frame["cov_age"] = (frame["patient_id"].str[1:].astype(int) * 3) % 5
    a = _run(*_frozen(tmp_path / "a")[:3])
    b = _run(*_frozen(tmp_path / "b", mutate=shift)[:3])
    assert a.covariate_baseline["test_metrics"] != b.covariate_baseline["test_metrics"]
    assert a.test_metrics == b.test_metrics  # the optical model ignores covariates


def test_baseline_is_reproducible(tmp_path):
    canonical, paths, record, _ = _frozen(tmp_path)
    assert _run(canonical, paths, record).to_dict() == _run(canonical, paths, record).to_dict()


def test_intercept_only_baseline_predicts_the_training_mean(tmp_path):
    canonical, paths, record, frames = _frozen(tmp_path, baseline=_baseline_block(columns=()))
    report = _run(canonical, paths, record, _config(covariate_columns=()))
    base = report.covariate_baseline
    assert base["intercept_only"] is True and base["model"] == INTERCEPT_ONLY_MODEL
    mean = frames["train"]["target_value"].mean()
    per_patient = frames["test"].groupby("patient_id")["target_value"].first()
    assert base["test_metrics"]["mae"] == pytest.approx(float(np.abs(per_patient - mean).mean()))


def test_not_declared_is_reported_explicitly(tmp_path):
    canonical, paths, record, _ = _frozen(tmp_path, baseline=None)
    report = _run(canonical, paths, record, _config(covariate_columns=None))
    assert report.covariate_baseline is None
    assert report.to_dict()["covariate_baseline"]["status"] == "not_declared"


# --- refusals before any model is fitted -------------------------------------------

@pytest.mark.parametrize("column", [
    "Treatment", "treatment", "blood(mg/dL)", "patient_id", "image_id", "target_value",
    "reference_method", "roi_x0", "exposure_us", "device_model", "quality_status",
    "valid_fraction", "linear_r_mean", "r_over_g", "split", "partition", "fold", "sha256",
])
def test_forbidden_covariate_names(column):
    assert covariate_name_errors([column], ("f1",))
    assert covariate_name_errors([f" {column.upper()} "], ("f1",))


def test_optical_feature_columns_cannot_be_covariates():
    assert covariate_name_errors(["F1"], ("f1", "f2"))
    with pytest.raises(ValueError, match="optical feature"):
        _config(covariate_columns=("cov_age", "f2"))


def test_forbidden_covariate_refuses_before_fit(tmp_path, no_fit):
    def add_treatment(frames):
        for frame in frames.values():
            frame["Treatment"] = 0
    block = {"covariate_columns": ["Treatment"], "covariate_provenance": {"Treatment": "source CSV"}}
    canonical, paths, record, _ = _frozen(tmp_path, mutate=add_treatment, baseline=block)
    with pytest.raises(ValueError, match="Forbidden covariates"):
        _run(canonical, paths, record, _config(covariate_columns=("Treatment",)))


@pytest.mark.parametrize("mutate, message", [
    (lambda f: f["train"].__setitem__("cov_age", np.nan), "missing or non-numeric"),
    (lambda f: f["test"].__setitem__("cov_age", "old"), "missing or non-numeric"),
    (lambda f: f.__setitem__("calibration", f["calibration"].drop(columns=["cov_weight"])),
     "missing covariate columns"),
    (lambda f: f["train"].__setitem__("cov_age", np.arange(len(f["train"]), dtype=float)),
     "varies within"),
    (lambda f: [fr.__setitem__("cov_weight", fr["target_value"]) for fr in f.values()],
     "copy of target_value"),
])
def test_invalid_covariate_values_refuse_before_fit(tmp_path, no_fit, mutate, message):
    canonical, paths, record, _ = _frozen(tmp_path, mutate=mutate)
    with pytest.raises(ValueError, match=message):
        _run(canonical, paths, record)


@pytest.mark.parametrize("config_cols, record_block, message", [
    (("cov_age",), "default", "covariate baseline differs"),
    (None, "default", "covariate baseline differs"),
    (tuple(COVARIATES), None, "covariate baseline differs"),
    (("cov_weight", "cov_age"), "default", "covariate baseline differs"),
])
def test_configuration_must_equal_the_freeze_record(tmp_path, no_fit, config_cols, record_block, message):
    canonical, paths, record, _ = _frozen(tmp_path, baseline=record_block)
    with pytest.raises(ValueError, match=message):
        _run(canonical, paths, record, _config(covariate_columns=config_cols))


def test_core_run_refuses_configured_baseline_without_declaration(tmp_path, no_fit):
    frames = {name: _rows(tmp_path, *span) for name, span in SPLITS.items()}
    with pytest.raises(ValueError, match="without a freeze-record declaration"):
        se.run_scientific_experiment(frames["train"], frames["calibration"], frames["test"],
                                     config=_config(), n_bootstrap=200, n_permutations=200)


# --- record parsing and freeze audit ------------------------------------------------

@pytest.mark.parametrize("block, message", [
    ("cov_age", "must be a mapping"),
    ({"covariate_columns": "cov_age", "covariate_provenance": {}}, "must be a list"),
    ({"covariate_columns": ["cov_age"]}, "must be a mapping"),
    ({"covariate_columns": ["cov_age", "COV_AGE"],
      "covariate_provenance": {"cov_age": "x", "COV_AGE": "y"}}, "unique"),
    ({"covariate_columns": ["cov_age"], "covariate_provenance": {}}, "exactly the declared"),
    ({"covariate_columns": ["cov_age"], "covariate_provenance": {"cov_age": "  "}}, "non-empty text"),
    ({"covariate_columns": [" cov_age"], "covariate_provenance": {" cov_age": "x"}}, "trimmed"),
    ({**_baseline_block(), "model": "random_forest"}, "unknown keys"),
])
def test_malformed_declarations_are_refused(block, message):
    with pytest.raises(ValueError, match=message):
        parse_covariate_baseline({"covariate_baseline": block})


def test_absent_or_null_declaration_means_no_baseline():
    assert parse_covariate_baseline({}) is None
    assert parse_covariate_baseline({"covariate_baseline": None}) is None


def test_freeze_audit_reports_leaky_or_malformed_declarations(tmp_path):
    canonical, paths, record, _ = _frozen(tmp_path)
    assert validate_frozen_benchmark_record(record, canonical_path=canonical, partition_paths=paths)["valid"]
    leaky = {**record, "covariate_baseline": {"covariate_columns": ["Treatment"],
                                              "covariate_provenance": {"Treatment": "x"}}}
    audit = validate_frozen_benchmark_record(leaky, canonical_path=canonical, partition_paths=paths)
    assert not audit["valid"] and any("Forbidden covariates" in e for e in audit["errors"])
    reused = {**record, "covariate_baseline": {"covariate_columns": ["f1"],
                                               "covariate_provenance": {"f1": "x"}}}
    audit = validate_frozen_benchmark_record(reused, canonical_path=canonical, partition_paths=paths)
    assert not audit["valid"]
    broken = {**record, "covariate_baseline": {"covariate_columns": ["cov_age"],
                                               "covariate_provenance": {}}}
    assert not validate_frozen_benchmark_record(
        broken, canonical_path=canonical, partition_paths=paths)["valid"]


# --- helpers -----------------------------------------------------------------------

def test_design_matrix_contains_only_declared_covariates():
    frame = pd.DataFrame({"cov_age": [1.0, 2.0], "f1": [9.0, 9.0], "target_value": [5.0, 6.0]})
    spec = CovariateBaselineSpec(("cov_age",), (("cov_age", "x"),))
    assert covariate_matrix(frame, spec).tolist() == [[1.0], [2.0]]
    assert covariate_matrix(frame, CovariateBaselineSpec((), ())).tolist() == [[0.0], [0.0]]


def test_paired_comparison_counts_patients_not_images():
    y = np.array([1.0, 1.0, 1.0, 3.0])
    optical = np.array([1.0, 1.0, 1.0, 3.0])          # exact
    baseline = np.array([2.0, 2.0, 2.0, 2.0])         # error 1 for each patient
    result = paired_patient_comparison(y, optical, baseline, ["a", "a", "a", "b"],
                                       n_bootstrap=200, random_seed=0)
    assert result["n_patients"] == 2
    assert result["mean_difference"] == pytest.approx(-1.0)


def _paired_inputs():
    rng = np.random.default_rng(7)
    patients = np.repeat([f"p{i}" for i in range(12)], 2)
    y = np.repeat(rng.normal(10.0, 2.0, 12), 2)
    optical = y + rng.normal(0.0, 1.0, y.size)
    baseline = y + rng.normal(0.0, 2.0, y.size)
    return y, optical, baseline, patients


def test_paired_comparison_records_seed_and_interval_method():
    y, optical, baseline, patients = _paired_inputs()
    result = paired_patient_comparison(y, optical, baseline, patients,
                                       n_bootstrap=300, random_seed=123)
    assert result["random_seed"] == 123
    assert result["confidence_interval_method"] == "percentile"
    assert result["n_bootstrap"] == 300 and result["confidence"] == 0.95


def test_recorded_seed_and_method_reproduce_the_interval():
    """Recomputing a percentile bootstrap from the recorded seed gives the reported
    bounds: the metadata describes the computation, it does not just label it."""
    y, optical, baseline, patients = _paired_inputs()
    result = paired_patient_comparison(y, optical, baseline, patients,
                                       n_bootstrap=500, random_seed=2026)
    frame = pd.DataFrame({"p": patients, "y": y, "o": optical, "b": baseline})
    per_patient = frame.groupby("p", sort=True)[["y", "o", "b"]].mean()
    diff = ((per_patient["o"] - per_patient["y"]).abs()
            - (per_patient["b"] - per_patient["y"]).abs()).to_numpy()
    rng = np.random.default_rng(result["random_seed"])
    boot = diff[rng.integers(0, diff.size, size=(result["n_bootstrap"], diff.size))].mean(axis=1)
    tail = (1.0 - result["confidence"]) / 2.0
    assert result["confidence_interval_method"] == "percentile"
    assert result["mean_difference"] == pytest.approx(diff.mean())
    assert result["ci_lower"] == pytest.approx(np.quantile(boot, tail))
    assert result["ci_upper"] == pytest.approx(np.quantile(boot, 1.0 - tail))


def test_paired_comparison_metadata_changes_no_number():
    """Same seed: identical numbers. Another seed: same point estimate, its own seed."""
    y, optical, baseline, patients = _paired_inputs()
    first = paired_patient_comparison(y, optical, baseline, patients,
                                      n_bootstrap=300, random_seed=5)
    again = paired_patient_comparison(y, optical, baseline, patients,
                                      n_bootstrap=300, random_seed=5)
    other = paired_patient_comparison(y, optical, baseline, patients,
                                      n_bootstrap=300, random_seed=6)
    assert first == again
    assert other["random_seed"] == 6
    assert other["mean_difference"] == first["mean_difference"]


def test_value_errors_carry_no_identifiers():
    frame = pd.DataFrame({"patient_id": ["SECRET1", "SECRET1"], "target_value": [1.0, 1.0],
                          "cov_age": [1.0, 2.0]})
    errors = covariate_value_errors({"train": frame}, ["cov_age"])
    assert errors and "SECRET1" not in " ".join(errors)


# --- CLI ---------------------------------------------------------------------------

def _cli_args(tmp_path, canonical, paths, record, *extra):
    record_path = tmp_path / "record.json"
    record_path.write_text(json.dumps(record), encoding="utf-8")
    return ["smartbio", "scientific-experiment", "--freeze-record", str(record_path),
            "--canonical", str(canonical), "--train", str(paths["train"]),
            "--calibration", str(paths["calibration"]), "--test", str(paths["test"]),
            "--dataset", "synthetic-w3", "--dataset-version", "1",
            "--split-protocol", "patient-level-train-calibration-frozen-test",
            "--biomarker", "hemoglobin", "--unit", "g/dL", "--features", "f1,f2,f3",
            "--bootstrap", "200", "--permutations", "200",
            "--output", str(tmp_path / "out" / "report.json"), *extra]


def test_cli_runs_declared_covariate_baseline(tmp_path, monkeypatch, capsys):
    canonical, paths, record, _ = _frozen(tmp_path)
    monkeypatch.setattr(sys, "argv", _cli_args(tmp_path, canonical, paths, record,
                                               "--covariates", "cov_age,cov_weight"))
    cli.main()
    report = json.loads(capsys.readouterr().out)
    assert report["covariate_baseline"]["status"] == "evaluated"


def test_cli_without_covariates_refuses_a_declared_baseline(tmp_path, monkeypatch):
    canonical, paths, record, _ = _frozen(tmp_path)
    monkeypatch.setattr(sys, "argv", _cli_args(tmp_path, canonical, paths, record))
    with pytest.raises(SystemExit, match="covariate baseline differs"):
        cli.main()


def test_cli_intercept_only_baseline(tmp_path, monkeypatch, capsys):
    canonical, paths, record, _ = _frozen(tmp_path, baseline=_baseline_block(columns=()))
    monkeypatch.setattr(sys, "argv", _cli_args(tmp_path, canonical, paths, record,
                                               "--intercept-only-baseline"))
    cli.main()
    assert json.loads(capsys.readouterr().out)["covariate_baseline"]["intercept_only"] is True


def test_cli_baseline_options_are_mutually_exclusive(tmp_path, monkeypatch):
    canonical, paths, record, _ = _frozen(tmp_path)
    monkeypatch.setattr(sys, "argv", _cli_args(tmp_path, canonical, paths, record,
                                               "--covariates", "cov_age",
                                               "--intercept-only-baseline"))
    with pytest.raises(SystemExit):
        cli.main()


# --- hardening (F1-F4) ---------------------------------------------------------------

@pytest.mark.parametrize("columns, provenance, message", [
    (("cov_age",), (("cov_age", ""),), "non-empty text"),
    (("cov_age",), (("cov_age", "   "),), "non-empty text"),
    (("cov_age",), (("other", "x"),), "exactly the declared"),
    (("cov_age",), (), "exactly the declared"),
    (("cov_age",), (("cov_age", "x"), ("cov_age", "y")), "exactly the declared"),
    ((), (("cov_age", "x"),), "exactly the declared"),
    ((" cov_age",), ((" cov_age", "x"),), "trimmed"),
    (("cov_age", "COV_AGE"), (("cov_age", "x"), ("COV_AGE", "y")), "unique"),
    ("cov_age", (("cov_age", "x"),), "list or tuple"),
    (("cov_age",), {"cov_age": "x"}, "pairs"),
    (("cov_age",), (("cov_age",),), "pairs"),
    (("cov_age",), (("cov_age", None),), "non-empty text"),
])
def test_spec_validates_itself_whatever_its_origin(columns, provenance, message):
    with pytest.raises(ValueError, match=message):
        CovariateBaselineSpec(columns, provenance)


def test_spec_normalizes_order_and_whitespace():
    spec = CovariateBaselineSpec(["b", "a"], [("a", " x "), ("b", "y")])
    assert spec.covariate_columns == ("b", "a")
    assert spec.provenance == (("b", "y"), ("a", "x"))


def test_core_api_refuses_a_duck_typed_spec(tmp_path, no_fit):
    class Fake:
        covariate_columns = ("cov_age",)
        provenance = ()
    frames = {name: _rows(tmp_path, *span) for name, span in SPLITS.items()}
    with pytest.raises(ValueError, match="must be a CovariateBaselineSpec"):
        se.run_scientific_experiment(frames["train"], frames["calibration"], frames["test"],
                                     config=_config(covariate_columns=("cov_age",)),
                                     n_bootstrap=200, n_permutations=200, covariate_baseline=Fake())


def test_core_api_baseline_is_marked_not_freeze_verified(tmp_path):
    frames = {name: _rows(tmp_path, *span) for name, span in SPLITS.items()}
    spec = CovariateBaselineSpec(("cov_age",), (("cov_age", "documented"),))
    report = se.run_scientific_experiment(frames["train"], frames["calibration"], frames["test"],
                                          config=_config(covariate_columns=("cov_age",)),
                                          n_bootstrap=200, n_permutations=200,
                                          covariate_baseline=spec)
    assert report.freeze_verified is False
    assert report.covariate_baseline["freeze_verified"] is False


def test_frozen_baseline_block_carries_freeze_verified(tmp_path):
    report = _run(*_frozen(tmp_path)[:3])
    assert report.covariate_baseline["freeze_verified"] is True
    assert report.to_dict()["covariate_baseline"]["freeze_verified"] is True


def test_baseline_uncertainty_has_the_optical_fields(tmp_path):
    report = _run(*_frozen(tmp_path)[:3])
    assert set(report.uncertainty) == set(report.covariate_baseline["uncertainty"])
    assert report.covariate_baseline["uncertainty"]["calibration_rmse"] >= 0


def test_intercept_only_is_the_mean_over_training_images():
    from smartbio.covariate_baseline import make_covariate_model
    spec = CovariateBaselineSpec((), ())
    _, model = make_covariate_model(spec, "ridge", {})
    train = pd.DataFrame({"target_value": [1.0, 1.0, 1.0, 5.0]})  # patient A x3, patient B x1
    model.fit(covariate_matrix(train, spec), train["target_value"])
    assert model.predict(covariate_matrix(train.iloc[:1], spec))[0] == pytest.approx(2.0)
