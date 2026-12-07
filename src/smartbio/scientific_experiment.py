"""Manifest-driven scientific experiment execution for SmartBio.

This module turns validated quantitative tables into a reproducible, leakage-safe
train/calibration/frozen-test experiment. It intentionally uses explicit feature
columns and existing baseline/uncertainty/statistical primitives.

This is an engineering/research execution layer, not a clinical validation tool.
"""
from __future__ import annotations

import hashlib
import io
import math
import numbers
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np
import pandas as pd

from .feature_contract import validate_feature_table
from .frozen_protocol import PARTITIONS, validate_frozen_benchmark_record
from .provenance_audit import audit_partition_image_content, audit_partitions
from .quantitative_runner import (
    run_quantitative_experiment,
    validate_quantitative_partition,
)
from .patient_aggregation import aggregate_by_patient
from .regression import make_baselines
from .schema import read_canonical_csv
from .uncertainty import (
    fit_split_conformal,
    interval_metrics,
    minimum_calibration_size,
    predict_interval,
)


@dataclass(frozen=True)
class ScientificExperimentConfig:
    """Immutable configuration for one reproducible quantitative experiment."""

    dataset: str
    dataset_version: str
    split_protocol: str
    biomarker: str
    unit: str
    feature_columns: tuple[str, ...]
    model: str = "ridge"
    calibration_id: str = "none"
    alpha: float = 0.10
    max_interval_width: float | None = None
    random_seed: int = 42

    def __post_init__(self) -> None:
        if not str(self.dataset).strip() or not str(self.dataset_version).strip():
            raise ValueError("dataset and dataset_version must be non-empty.")
        if not str(self.split_protocol).strip():
            raise ValueError("split_protocol must be non-empty.")
        if self.biomarker not in {"hemoglobin", "bilirubin"}:
            raise ValueError("biomarker must be 'hemoglobin' or 'bilirubin'.")
        if not str(self.unit).strip():
            raise ValueError("unit must be non-empty.")
        if not self.feature_columns:
            raise ValueError("At least one explicit feature column is required.")
        if len(set(self.feature_columns)) != len(self.feature_columns):
            raise ValueError("feature_columns must be unique.")
        if not 0 < self.alpha < 1:
            raise ValueError("alpha must be in (0,1).")
        if self.max_interval_width is not None and (
            not np.isfinite(self.max_interval_width) or self.max_interval_width <= 0
        ):
            raise ValueError("max_interval_width must be finite and > 0 when provided.")
        if self.random_seed < 0:
            raise ValueError("random_seed must be non-negative.")


@dataclass(frozen=True)
class ScientificExperimentReport:
    """Complete result of one frozen-test experiment."""

    manifest_hash: str
    dataset: str
    dataset_version: str
    biomarker: str
    unit: str
    model: str
    feature_columns: tuple[str, ...]
    n_train: int
    n_calibration: int
    n_test: int
    n_test_patients: int
    test_metrics: dict[str, float]
    uncertainty: dict[str, float]
    abstained_test: int
    max_interval_width: float | None
    # True only when run through run_frozen_scientific_experiment, i.e. after a
    # passing freeze audit, hash-verified partitions and an image content check.
    freeze_verified: bool = False
    image_content_check: dict[str, object] | None = None
    # Metrics, conformal calibration, coverage and abstention count patients.
    n_calibration_patients: int = 0
    analysis_unit: str = "patient"
    image_level_diagnostics: dict[str, float] | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "manifest_hash": self.manifest_hash,
            "dataset": self.dataset,
            "dataset_version": self.dataset_version,
            "biomarker": self.biomarker,
            "unit": self.unit,
            "model": self.model,
            "feature_columns": list(self.feature_columns),
            "n_train": self.n_train,
            "n_calibration": self.n_calibration,
            "n_test": self.n_test,
            "n_test_patients": self.n_test_patients,
            "test_metrics": self.test_metrics,
            "uncertainty": self.uncertainty,
            "abstained_test": self.abstained_test,
            "max_interval_width": self.max_interval_width,
            "n_calibration_patients": self.n_calibration_patients,
            "analysis_unit": self.analysis_unit,
            "image_level_diagnostics": self.image_level_diagnostics,
            "freeze_verified": self.freeze_verified,
            "image_content_check": self.image_content_check,
        }


def _validate_features(frame: pd.DataFrame, columns: Sequence[str], name: str) -> None:
    missing = set(columns) - set(frame.columns)
    if missing:
        raise ValueError(f"{name}: missing feature columns: {sorted(missing)}")
    values = frame[list(columns)].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError(f"{name}: selected features must be finite numeric values.")


def _validate_targets(frame: pd.DataFrame, *, biomarker: str, unit: str, name: str) -> None:
    required = {"patient_id", "image_id", "acquisition_id", "target_value", "biomarker", "target_unit"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"{name}: missing required experiment columns: {sorted(missing)}")
    if not (frame["biomarker"].astype(str).str.strip().str.lower() == biomarker).all():
        raise ValueError(f"{name}: biomarker does not match experiment configuration.")
    if not (frame["target_unit"].astype(str).str.strip() == unit).all():
        raise ValueError(f"{name}: target unit does not match experiment configuration.")
    target = pd.to_numeric(frame["target_value"], errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(target).all():
        raise ValueError(f"{name}: target_value must be finite numeric values.")


def run_scientific_experiment(
    train: pd.DataFrame,
    calibration: pd.DataFrame,
    test: pd.DataFrame,
    *,
    config: ScientificExperimentConfig,
    n_bootstrap: int = 2000,
    n_permutations: int = 2000,
) -> ScientificExperimentReport:
    """Fit on development data, calibrate uncertainty once, and evaluate frozen test.

    No feature selection, model selection, calibration, or threshold tuning is
    performed on the frozen test partition.
    """
    partitions = {"train": train, "calibration": calibration, "test": test}
    for name, frame in partitions.items():
        if frame.empty:
            raise ValueError(f"{name} partition must not be empty.")
        _validate_targets(frame, biomarker=config.biomarker, unit=config.unit, name=name)
        _validate_features(frame, config.feature_columns, name)

    # Only quality-gated, consistently calibrated, leakage-free features may
    # reach a model.
    contract_errors = validate_feature_table(
        partitions, config.feature_columns, calibration_id=config.calibration_id
    )
    if contract_errors:
        raise ValueError(
            "Feature-table contract failed before model fitting: "
            + "; ".join(contract_errors)
        )

    # Run the full quantitative contract on every partition before fitting.
    # No model is fitted when target provenance, acquisition metadata, or ROI
    # geometry fails validation.
    preflight_errors: list[str] = []
    for name, frame in partitions.items():
        preflight_errors.extend(
            validate_quantitative_partition(
                frame,
                name,
                biomarker=config.biomarker,
                unit=config.unit,
            )
        )
    if preflight_errors:
        raise ValueError(
            "Quantitative preflight failed before model fitting: "
            + "; ".join(preflight_errors)
        )

    identity = audit_partitions(partitions, sample_col="image_id")
    if not identity.passed:
        raise ValueError("Patient/acquisition/sample overlap detected between partitions.")

    # Calibration and evaluation count each patient once. Check, before any
    # model is built, that the patient is a single measurement unit in those
    # partitions and that calibration has enough patients for alpha.
    for name in ("calibration", "test"):
        frame = partitions[name]
        target = frame["target_value"].to_numpy(dtype=float)
        try:
            aggregate_by_patient(target, target, frame["patient_id"].to_numpy())
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from exc
    n_calibration_patients = int(calibration["patient_id"].nunique())
    if n_calibration_patients < minimum_calibration_size(config.alpha):
        raise ValueError(
            f"calibration: {n_calibration_patients} patient(s); split-conformal "
            f"calibration at alpha={config.alpha:g} needs at least "
            f"{minimum_calibration_size(config.alpha)} patients."
        )

    models = make_baselines(random_state=config.random_seed)
    if config.model not in models:
        raise ValueError(f"Unknown baseline model: {config.model}")
    model = models[config.model]

    x_train = train[list(config.feature_columns)].to_numpy(dtype=float)
    y_train = train["target_value"].to_numpy(dtype=float)
    x_cal = calibration[list(config.feature_columns)].to_numpy(dtype=float)
    y_cal = calibration["target_value"].to_numpy(dtype=float)
    x_test = test[list(config.feature_columns)].to_numpy(dtype=float)
    y_test = test["target_value"].to_numpy(dtype=float)

    model.fit(x_train, y_train)
    pred_cal = np.asarray(model.predict(x_cal), dtype=float)
    pred_test = np.asarray(model.predict(x_test), dtype=float)

    # Patient-level split conformal: one residual per calibration patient,
    # one interval per test patient (mean of that patient's image predictions).
    cal_patients = aggregate_by_patient(y_cal, pred_cal, calibration["patient_id"].to_numpy())
    test_patients = aggregate_by_patient(y_test, pred_test, test["patient_id"].to_numpy())
    conformal = fit_split_conformal(cal_patients.y_true, cal_patients.y_pred, alpha=config.alpha)
    lower, upper = predict_interval(test_patients.y_pred, conformal)
    uncertainty = interval_metrics(test_patients.y_true, lower, upper)

    evaluation = run_quantitative_experiment(
        test,
        pred_test,
        dataset=config.dataset,
        dataset_version=config.dataset_version,
        split_protocol=config.split_protocol,
        feature_set=",".join(config.feature_columns),
        model=config.model,
        calibration_id=config.calibration_id,
        uncertainty_id=f"split-conformal-alpha-{config.alpha:g}",
        expected_biomarker=config.biomarker,
        expected_unit=config.unit,
        development_frame=train,
        calibration_frame=calibration,
        n_bootstrap=n_bootstrap,
        n_permutations=n_permutations,
        random_seed=config.random_seed,
    )
    if not evaluation.passed or evaluation.benchmark is None:
        raise ValueError(
            "Scientific benchmark gate failed: "
            + "; ".join(evaluation.preflight_errors)
        )

    if config.max_interval_width is None:
        abstained = 0
    else:
        abstained = int(np.sum((upper - lower) > config.max_interval_width))

    return ScientificExperimentReport(
        manifest_hash=evaluation.manifest_hash,
        dataset=config.dataset,
        dataset_version=config.dataset_version,
        biomarker=config.biomarker,
        unit=config.unit,
        model=config.model,
        feature_columns=tuple(config.feature_columns),
        n_train=len(train),
        n_calibration=len(calibration),
        n_test=len(test),
        n_test_patients=int(test["patient_id"].nunique()),
        test_metrics=dict(evaluation.benchmark.benchmark.metrics),
        uncertainty={
            **uncertainty,
            "conformal_alpha": float(conformal.alpha),
            "conformal_quantile": float(conformal.quantile),
            "calibration_rmse": float(conformal.calibration_rmse),
            "calibration_n": int(conformal.n_calibration),
            "unit": "patient",
            "aggregation_rule": cal_patients.rule,
        },
        abstained_test=abstained,
        n_calibration_patients=n_calibration_patients,
        image_level_diagnostics=evaluation.benchmark.benchmark.image_level_diagnostics,
        max_interval_width=config.max_interval_width,
    )


PARTITION_HASH_FIELDS = {
    "train": "development_partition_sha256",
    "calibration": "calibration_partition_sha256",
    "test": "frozen_test_partition_sha256",
}


def _same_text(record_value, expected) -> bool:
    return str(record_value).strip() == str(expected).strip()


def _freeze_record_config_errors(
    record: Mapping[str, object], config: ScientificExperimentConfig
) -> list[str]:
    """The experiment must run exactly what was frozen, nothing chosen afterwards."""
    errors: list[str] = []
    if str(record.get("biomarker", "")).strip().lower() != config.biomarker:
        errors.append("biomarker differs from the freeze record.")
    if not _same_text(record.get("target_unit", ""), config.unit):
        errors.append("unit differs from the freeze record.")
    if not _same_text(record.get("dataset_name", ""), config.dataset):
        errors.append("dataset differs from the freeze record's dataset_name.")
    if not _same_text(record.get("dataset_version", ""), config.dataset_version):
        errors.append("dataset_version differs from the freeze record.")

    frozen_features = record.get("ordered_feature_columns")
    if not isinstance(frozen_features, (list, tuple)) or \
            [str(c) for c in frozen_features] != list(config.feature_columns):
        errors.append("feature columns differ from ordered_feature_columns (names and order).")

    model_spec = record.get("model_and_hyperparameters")
    if not isinstance(model_spec, Mapping) or "model" not in model_spec:
        errors.append("model_and_hyperparameters must be a mapping with a 'model' key.")
    elif not _same_text(model_spec["model"], config.model):
        errors.append("model differs from the freeze record.")

    uncertainty = record.get("uncertainty_configuration")
    if not isinstance(uncertainty, Mapping) or "alpha" not in uncertainty:
        errors.append("uncertainty_configuration must be a mapping with an 'alpha' key.")
    else:
        alpha = uncertainty["alpha"]
        if isinstance(alpha, bool) or not isinstance(alpha, numbers.Real) or \
                not math.isclose(float(alpha), config.alpha, rel_tol=0, abs_tol=1e-12):
            errors.append("alpha differs from the freeze record.")
        frozen_width = uncertainty.get("max_interval_width")
        if frozen_width is None or config.max_interval_width is None:
            if frozen_width is not None or config.max_interval_width is not None:
                errors.append("max_interval_width differs from the freeze record.")
        elif isinstance(frozen_width, bool) or not isinstance(frozen_width, numbers.Real) or \
                not math.isclose(float(frozen_width), config.max_interval_width,
                                 rel_tol=0, abs_tol=1e-12):
            errors.append("max_interval_width differs from the freeze record.")

    seed = record.get("random_seed")
    if isinstance(seed, bool) or not isinstance(seed, numbers.Integral) or int(seed) != config.random_seed:
        errors.append("random_seed differs from the freeze record.")
    return errors


def _read_frozen_partition(path, expected_sha256: str, name: str) -> pd.DataFrame:
    """Parse exactly the bytes whose hash matches the freeze record.

    Hashing and parsing the same in-memory bytes closes the window in which a
    file could change between the freeze audit and the experiment.
    """
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != str(expected_sha256).strip().lower():
        raise ValueError(f"{name} partition changed after the freeze audit.")
    return read_canonical_csv(io.BytesIO(data))


def run_frozen_scientific_experiment(
    record: Mapping[str, object],
    *,
    canonical_path,
    partition_paths: Mapping[str, object],
    config: ScientificExperimentConfig,
    n_bootstrap: int = 2000,
    n_permutations: int = 2000,
) -> ScientificExperimentReport:
    """Run an experiment only on frozen, hash-verified, content-disjoint partitions.

    Fail-closed order, all before any model is fitted:
    1. the freeze audit (record fields, canonical and partition SHA-256,
       canonical membership, identity overlap) must PASS;
    2. the experiment configuration must equal the frozen one;
    3. each partition is parsed from the exact bytes whose SHA-256 was frozen;
    4. every image file is hashed: no content may cross partitions or patients.
    Then the regular experiment gates (feature contract, quantitative preflight,
    identity overlap) run as usual.
    """
    audit = validate_frozen_benchmark_record(
        record, canonical_path=canonical_path, partition_paths=partition_paths
    )
    if not audit["valid"]:
        raise ValueError("Freeze audit failed: " + "; ".join(audit["errors"]))

    config_errors = _freeze_record_config_errors(record, config)
    if config_errors:
        raise ValueError(
            "Experiment configuration does not match the freeze record: "
            + "; ".join(config_errors)
        )

    frames = {
        name: _read_frozen_partition(
            partition_paths[name], record[PARTITION_HASH_FIELDS[name]], name
        )
        for name in PARTITIONS
    }
    image_check = audit_partition_image_content(frames)

    report = run_scientific_experiment(
        frames["train"],
        frames["calibration"],
        frames["test"],
        config=config,
        n_bootstrap=n_bootstrap,
        n_permutations=n_permutations,
    )
    return replace(report, freeze_verified=True, image_content_check=image_check)
