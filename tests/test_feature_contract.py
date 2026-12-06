"""Tests for the fail-closed feature-table contract (synthetic data only)."""
import pandas as pd
import pytest

from smartbio.feature_contract import FORBIDDEN_FEATURE_COLUMNS, validate_feature_table
from smartbio.scientific_experiment import run_scientific_experiment
from test_scientific_experiment import _config, _frame


def _part(n=3, **columns):
    frame = pd.DataFrame({
        "quality_status": ["PASS"] * n,
        "feature_error": [None] * n,
        "calibration_status": ["uncalibrated"] * n,
        "calibration_id": [None] * n,
        "f1": [0.1 * (i + 1) for i in range(n)],
    })
    for name, value in columns.items():
        frame[name] = value
    return frame


def _parts(**by_name):
    parts = {"train": _part(), "calibration": _part(), "test": _part()}
    parts.update(by_name)
    return parts


def test_clean_uncalibrated_tables_pass():
    assert validate_feature_table(_parts(), ["f1"]) == []


def test_clean_calibrated_tables_pass_when_declared():
    cal = dict(calibration_status="calibrated", calibration_id="cal-v1")
    parts = {k: _part(**cal) for k in ("train", "calibration", "test")}
    assert validate_feature_table(parts, ["f1"], calibration_id="cal-v1") == []


@pytest.mark.parametrize("column", [
    "Treatment", "treatment", "blood(mg/dL)", "patient_id", "target_value",
    "quality_status", "valid_fraction", "calibration_id", "feature_error",
])
def test_forbidden_model_inputs_are_rejected(column):
    errors = validate_feature_table(_parts(), ["f1", column])
    assert any("Forbidden model input" in e and column in e for e in errors)


def test_forbidden_list_covers_gated_provenance():
    for name in ("quality_status", "calibration_status", "calibration_id",
                 "valid_fraction", "saturation_fraction", "n_valid_pixels"):
        assert name in FORBIDDEN_FEATURE_COLUMNS


def test_failed_quality_rows_are_rejected():
    errors = validate_feature_table(_parts(test=_part(quality_status=["PASS", "FAIL", "PASS"])), ["f1"])
    assert any("test: 1 row(s) did not pass" in e for e in errors)


def test_missing_quality_status_is_rejected():
    errors = validate_feature_table(_parts(train=_part().drop(columns="quality_status")), ["f1"])
    assert any("train: quality_status column is required" in e for e in errors)


def test_rows_with_feature_error_are_rejected():
    errors = validate_feature_table(_parts(calibration=_part(feature_error=[None, "boom", None])), ["f1"])
    assert any("calibration: 1 row(s) carry a feature_error" in e for e in errors)


def test_missing_calibration_status_is_rejected():
    errors = validate_feature_table(_parts(test=_part().drop(columns="calibration_status")), ["f1"])
    assert any("test: calibration_status column is required" in e for e in errors)


def test_mixed_calibration_across_partitions_is_rejected():
    calibrated = _part(calibration_status="calibrated", calibration_id="cal-v1")
    errors = validate_feature_table(_parts(test=calibrated), ["f1"])
    assert any("share one calibration state" in e for e in errors)


def test_uncalibrated_rows_with_calibration_id_are_rejected():
    parts = {k: _part(calibration_id="cal-v1") for k in ("train", "calibration", "test")}
    errors = validate_feature_table(parts, ["f1"])
    assert any("must not carry a calibration_id" in e for e in errors)


def test_calibrated_rows_without_id_are_rejected():
    parts = {k: _part(calibration_status="calibrated") for k in ("train", "calibration", "test")}
    errors = validate_feature_table(parts, ["f1"])
    assert any("must carry a calibration_id" in e for e in errors)


def test_declared_calibration_must_match_features():
    cal = dict(calibration_status="calibrated", calibration_id="cal-v1")
    parts = {k: _part(**cal) for k in ("train", "calibration", "test")}
    assert any("use 'cal-v1'" in e for e in validate_feature_table(parts, ["f1"], calibration_id="cal-v2"))
    assert any("uncalibrated" in e for e in validate_feature_table(_parts(), ["f1"], calibration_id="cal-v2"))


def test_unknown_calibration_status_is_rejected():
    parts = {k: _part(calibration_status="maybe") for k in ("train", "calibration", "test")}
    assert any("Unsupported calibration_status" in e for e in validate_feature_table(parts, ["f1"]))


@pytest.mark.parametrize("breach", ["fail_row", "treatment_feature", "mixed_calibration"])
def test_engine_refuses_before_any_model_is_built(monkeypatch, breach):
    train, calibration, test = _frame(0, 12), _frame(12, 8), _frame(20, 10)
    features = ("f1", "f2", "f3")
    if breach == "fail_row":
        test.loc[test.index[0], "quality_status"] = "FAIL"
    elif breach == "treatment_feature":
        for frame in (train, calibration, test):
            frame["Treatment"] = 0
        features = ("f1", "Treatment")
    else:
        test["calibration_status"] = "calibrated"
        test["calibration_id"] = "cal-v1"

    def model_must_not_be_built(*args, **kwargs):
        raise AssertionError("model construction must not occur after a failed feature contract")

    monkeypatch.setattr("smartbio.scientific_experiment.make_baselines", model_must_not_be_built)
    config = _config()
    config = type(config)(**{**config.__dict__, "feature_columns": features})
    with pytest.raises(ValueError, match="Feature-table contract failed before model fitting"):
        run_scientific_experiment(train, calibration, test, config=config,
                                  n_bootstrap=100, n_permutations=100)
