"""W5: metrics and split-conformal calibration count each patient once.

Synthetic fixtures only. Refusal tests install a model factory that fails if it
is called, proving that no model is fitted when a patient-level guard trips.
"""
import numpy as np
import pandas as pd
import pytest

from smartbio import scientific_experiment as se
from smartbio.benchmark import build_benchmark_report
from smartbio.patient_aggregation import AGGREGATION_RULE, aggregate_by_patient
from smartbio.scientific_experiment import ScientificExperimentConfig, run_scientific_experiment
from smartbio.uncertainty import fit_split_conformal, minimum_calibration_size


# --- aggregate_by_patient ----------------------------------------------------

def test_aggregation_averages_predictions_per_patient():
    agg = aggregate_by_patient([5, 5, 5, 9], [4, 6, 8, 9], ["a", "a", "a", "b"])
    assert agg.patient_ids == ("a", "b")
    assert agg.y_true.tolist() == [5.0, 9.0]
    assert agg.y_pred.tolist() == [6.0, 9.0]
    assert agg.n_images.tolist() == [3, 1]
    assert agg.rule == AGGREGATION_RULE


def test_aggregation_keeps_identities_as_exact_strings():
    agg = aggregate_by_patient([1, 2, 3], [1, 2, 3], ["0001", "01", "1"])
    assert agg.n_patients == 3


def test_aggregation_refuses_target_varying_within_patient():
    with pytest.raises(ValueError, match="more than one reference target"):
        aggregate_by_patient([5, 6], [5, 6], ["a", "a"])


@pytest.mark.parametrize("y,p,ids,match", [
    ([1, 2], [1], ["a", "b"], "aligned"),
    ([], [], [], "aligned"),
    ([1, np.nan], [1, 2], ["a", "b"], "finite"),
    ([1, 2], [1, 2], ["a", None], "valid identifiers"),
    ([1, 2], [1, 2], ["a", " "], "valid identifiers"),
])
def test_aggregation_refuses_invalid_inputs(y, p, ids, match):
    with pytest.raises(ValueError, match=match):
        aggregate_by_patient(y, p, ids)


# --- conformal calibration size -------------------------------------------------

@pytest.mark.parametrize("alpha,minimum", [(0.10, 9), (0.20, 4), (0.05, 19), (0.5, 1)])
def test_minimum_calibration_size(alpha, minimum):
    assert minimum_calibration_size(alpha) == minimum


def test_conformal_refuses_instead_of_clamping_the_rank():
    """Before W5, n=8 at alpha=0.1 silently returned the largest residual."""
    with pytest.raises(ValueError, match="at least 9 independent calibration units"):
        fit_split_conformal(np.zeros(8), np.arange(8.0), alpha=0.10)


def test_conformal_uses_finite_sample_rank_once_enough_units():
    residuals = np.arange(19.0)
    model = fit_split_conformal(np.zeros(19), residuals, alpha=0.10)
    assert model.quantile == 17.0  # ceil(20 * 0.9) = 18th smallest residual
    assert fit_split_conformal(np.zeros(9), np.arange(9.0), alpha=0.10).quantile == 8.0


# --- benchmark report ------------------------------------------------------------

def _benchmark(y, p, groups):
    return build_benchmark_report(
        y, p, groups, manifest_hash="h", n_bootstrap=300, n_permutations=300, random_state=3,
    )


def _patients(n=10):
    y = np.arange(10.0, 10.0 + 2 * n, 2.0)
    p = y + np.linspace(-1.5, 2.0, n)
    return y, p, [f"p{i}" for i in range(n)]


def test_benchmark_is_invariant_to_one_patient_having_many_images():
    y, p, ids = _patients()
    base = _benchmark(y, p, ids)
    # Patient p9 (largest error) now contributes 10 identical images.
    y2 = np.concatenate([y, np.repeat(y[-1], 9)])
    p2 = np.concatenate([p, np.repeat(p[-1], 9)])
    many = _benchmark(y2, p2, ids + ["p9"] * 9)
    assert many.metrics == base.metrics
    assert many.cluster_ci == base.cluster_ci
    assert many.permutation == base.permutation
    assert many.n_patients == base.n_patients == 10
    assert many.n_rows == 19
    assert many.image_level_diagnostics["mae"] > base.image_level_diagnostics["mae"]


def test_benchmark_with_one_image_per_patient_matches_image_level():
    y, p, ids = _patients()
    report = _benchmark(y, p, ids)
    assert report.analysis_unit == "patient"
    assert report.metrics == report.image_level_diagnostics


def test_benchmark_refuses_target_varying_within_patient():
    with pytest.raises(ValueError, match="more than one reference target"):
        _benchmark([10, 11, 20], [10, 11, 20], ["a", "a", "b"])


# --- experiment integration --------------------------------------------------------

def _rows(start, n_patients, images_per_patient=3):
    rows = []
    for i in range(start, start + n_patients):
        for k in range(images_per_patient):
            jitter = 0.003 * (k - 1)
            rows.append({
                "patient_id": f"p{i}", "image_id": f"img{i}-{k}", "acquisition_id": f"acq{i}-{k}",
                "biomarker": "hemoglobin", "target_value": 10.0 + 0.12 * i, "target_unit": "g/dL",
                "target_source": "lab", "reference_method": "CBC",
                "reference_measurement_id": f"ref{i}", "reference_type": "laboratory",
                "device_model": "PhoneA", "exposure_us": 10000, "iso": 100,
                "white_balance_mode": "locked", "working_distance_mm": 50.0,
                "incidence_angle_deg": 0.0, "illumination": "flash",
                "roi_type": "conjunctiva", "roi_x0": 10, "roi_y0": 10, "roi_x1": 100, "roi_y1": 100,
                "image_width": 200, "image_height": 200,
                "quality_status": "PASS", "calibration_status": "uncalibrated", "calibration_id": None,
                "f1": 0.20 + 0.02 * i + jitter, "f2": 0.40 + 0.01 * i - jitter, "f3": 0.30 + 0.015 * i,
            })
    return pd.DataFrame(rows)


def _config(**overrides):
    values = dict(
        dataset="synthetic-engine-test", dataset_version="1", split_protocol="patient-level",
        biomarker="hemoglobin", unit="g/dL", feature_columns=("f1", "f2", "f3"),
        model="ridge", alpha=0.10, random_seed=42,
    )
    values.update(overrides)
    return ScientificExperimentConfig(**values)


def _run(train, calibration, test, **config):
    return run_scientific_experiment(
        train, calibration, test, config=_config(**config), n_bootstrap=200, n_permutations=200,
    )


@pytest.fixture
def no_fit(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("a model was built although a guard should have refused")
    monkeypatch.setattr(se, "make_baselines", forbidden)


def test_experiment_calibrates_and_reports_per_patient():
    report = _run(_rows(0, 12), _rows(12, 10), _rows(22, 10), max_interval_width=50.0)
    assert report.analysis_unit == "patient"
    assert report.n_calibration == 30 and report.n_calibration_patients == 10
    assert report.n_test == 30 and report.n_test_patients == 10
    assert report.uncertainty["calibration_n"] == 10
    assert report.uncertainty["n"] == 10
    assert report.uncertainty["unit"] == "patient"
    assert report.abstained_test == 0
    assert set(report.image_level_diagnostics) == set(report.test_metrics)
    assert report.to_dict()["analysis_unit"] == "patient"


def test_experiment_metrics_ignore_how_many_images_a_test_patient_has():
    train, calibration, test = _rows(0, 12), _rows(12, 10), _rows(22, 10)
    base = _run(train, calibration, test)
    extra = test[test["patient_id"] == "p31"].copy()
    extra = pd.concat([extra] * 4, ignore_index=True)
    extra["image_id"] = [f"dup{k}" for k in range(len(extra))]
    extra["acquisition_id"] = [f"dupacq{k}" for k in range(len(extra))]
    many = _run(train, calibration, pd.concat([test, extra], ignore_index=True))
    assert many.n_test == base.n_test + 12
    assert many.test_metrics == pytest.approx(base.test_metrics)
    assert many.uncertainty["coverage"] == base.uncertainty["coverage"]
    assert many.uncertainty["n"] == base.uncertainty["n"] == 10


def test_calibration_size_is_counted_in_patients_not_images(no_fit):
    # 4 patients x 3 images = 12 rows: enough rows, not enough patients.
    with pytest.raises(ValueError, match="4 patient\\(s\\).*at least 9 patients"):
        _run(_rows(0, 12), _rows(12, 4), _rows(22, 10))


def test_refuses_target_varying_within_test_patient_before_fitting(no_fit):
    test = _rows(22, 10)
    test.loc[0, "target_value"] += 1.0
    with pytest.raises(ValueError, match="test: 1 patient\\(s\\) have more than one reference target"):
        _run(_rows(0, 12), _rows(12, 10), test)


def test_abstention_counts_patients():
    report = _run(_rows(0, 12), _rows(12, 10), _rows(22, 10), max_interval_width=1e-9)
    assert report.abstained_test == 10
