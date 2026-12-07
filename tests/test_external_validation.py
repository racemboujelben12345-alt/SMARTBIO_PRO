from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from smartbio.external_validation import evaluate_frozen_external, validate_external_partition
from smartbio.uncertainty import fit_split_conformal


def _frame(dataset: str, patients: list[str]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "patient_id": patients,
            "biomarker": ["hemoglobin"] * len(patients),
            "target_unit": ["g/dL"] * len(patients),
            "dataset": [dataset] * len(patients),
        }
    )


def test_external_contract_accepts_independent_matching_data():
    development = _frame("development", ["p1", "p2"])
    external = _frame("external_a", ["p3", "p4"])
    contract = validate_external_partition(
        external,
        development=development,
        biomarker="hemoglobin",
        target_unit="g/dL",
        external_dataset="external_a",
    )
    assert contract.n_records == 2
    assert contract.n_patients == 2


def test_external_contract_rejects_patient_overlap():
    development = _frame("development", ["p1", "p2"])
    external = _frame("external_a", ["p2", "p3"])
    with pytest.raises(ValueError, match="patient overlap"):
        validate_external_partition(
            external,
            development=development,
            biomarker="hemoglobin",
            target_unit="g/dL",
            external_dataset="external_a",
        )


@pytest.mark.parametrize(
    ("column", "value", "message"),
    [
        ("biomarker", "bilirubin", "biomarker"),
        ("target_unit", "mmol/L", "target unit"),
        ("dataset", "wrong_dataset", "dataset identity"),
    ],
)
def test_external_contract_rejects_metadata_mismatch(column, value, message):
    development = _frame("development", ["p1"])
    external = _frame("external_a", ["p2"])
    external.loc[0, column] = value
    with pytest.raises(ValueError, match=message):
        validate_external_partition(
            external,
            development=development,
            biomarker="hemoglobin",
            target_unit="g/dL",
            external_dataset="external_a",
        )


def test_frozen_external_scoring_returns_regression_and_interval_metrics():
    interval_model = fit_split_conformal(np.zeros(9), np.linspace(0.0, 2.0, 9), alpha=0.10)
    out = evaluate_frozen_external(
        [10.0, 12.0, 14.0],
        [11.0, 11.0, 13.0],
        patient_ids=["p1", "p2", "p3"],
        model="ridge",
        interval_model=interval_model,
    )
    assert out["model"] == "ridge"
    assert np.isclose(out["mae"], 1.0)
    assert np.isclose(out["rmse"], 1.0)
    assert np.isclose(out["coverage"], 1.0)
    assert out["n"] == 3
    assert out["analysis_unit"] == "patient"


# --- Patient-level external scoring -------------------------------------------

def _interval_model(q=1.0):
    # 9 calibration patients with residuals 0..q: quantile = q at alpha=0.1.
    return fit_split_conformal(np.zeros(9), np.linspace(0.0, q, 9), alpha=0.10)


def _external(n=8):
    y = np.arange(10.0, 10.0 + 2 * n, 2.0)
    p = y + np.linspace(-0.8, 1.5, n)
    return y, p, [f"e{i}" for i in range(n)]


def test_external_metrics_ignore_how_many_images_a_patient_has():
    y, p, ids = _external()
    base = evaluate_frozen_external(y, p, patient_ids=ids, model="ridge",
                                    interval_model=_interval_model())
    many = evaluate_frozen_external(
        np.concatenate([y, np.repeat(y[-1], 9)]),
        np.concatenate([p, np.repeat(p[-1], 9)]),
        patient_ids=ids + [ids[-1]] * 9, model="ridge", interval_model=_interval_model(),
    )
    for key in ("mae", "rmse", "r2", "pearson_r", "bland_altman_bias", "coverage",
                "mean_interval_width"):
        assert many[key] == base[key], key
    assert many["n"] == base["n"] == 8
    assert many["n_images"] == 17
    assert many["image_level_diagnostics"]["mae"] > base["image_level_diagnostics"]["mae"]


def test_external_averages_image_predictions_per_patient():
    out = evaluate_frozen_external([10, 10, 20, 20], [9, 13, 19, 23],
                                   patient_ids=["a", "a", "b", "b"], model="ridge")
    # Patient means 11 and 21: error 1 each, while image errors average 2.
    assert np.isclose(out["mae"], 1.0)
    assert np.isclose(out["image_level_diagnostics"]["mae"], 2.0)
    assert out["n"] == 2 and out["n_images"] == 4


def test_external_coverage_is_counted_per_patient():
    # Patient a: one bad image and four good ones; its mean is covered.
    # Image-level coverage would be 5/6, patient-level coverage is 2/2.
    out = evaluate_frozen_external(
        [10, 10, 10, 10, 10, 20], [10.5, 10.5, 10.5, 10.5, 7.0, 20.5],
        patient_ids=["a"] * 5 + ["b"], model="ridge", interval_model=_interval_model(1.0),
    )
    assert out["coverage"] == 1.0


def test_external_refuses_target_varying_within_patient():
    with pytest.raises(ValueError, match="more than one reference target"):
        evaluate_frozen_external([10, 11], [10, 11], patient_ids=["a", "a"], model="ridge")


def test_external_keeps_patient_ids_as_exact_strings():
    out = evaluate_frozen_external([1, 2, 3], [1, 2, 3], patient_ids=["0001", "01", "1"],
                                   model="ridge")
    assert out["n"] == 3


def test_external_requires_patient_ids():
    with pytest.raises(TypeError, match="patient_ids"):
        evaluate_frozen_external([10, 12], [10, 12], model="ridge")


def test_external_rejects_image_level_interval_bounds():
    with pytest.raises(TypeError, match="lower"):
        evaluate_frozen_external([10, 12], [10, 12], patient_ids=["a", "b"], model="ridge",
                                 lower=[9, 11], upper=[11, 13])


def test_external_requires_a_frozen_conformal_model_for_intervals():
    with pytest.raises(ValueError, match="ConformalIntervalModel"):
        evaluate_frozen_external([10, 12], [10, 12], patient_ids=["a", "b"], model="ridge",
                                 interval_model={"quantile": 1.0})
