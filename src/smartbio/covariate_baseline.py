"""W3: covariate-only baseline, evaluated beside the optical model.

An optical model is only informative if it beats what non-optical covariates
already predict. This module defines that baseline. It is fail-closed:

- the baseline runs only when the freeze record declares it
  (``covariate_baseline``); no covariate is ever chosen by the software;
- every covariate needs a written provenance in the record (source, unit,
  timing relative to the measurement). The text is recorded, not verified;
- identity, target, reference, provenance, ROI/acquisition, quality-gate,
  optical-feature, split and known-leakage columns (e.g. NeoJaundice
  ``Treatment``) are refused, as is any column the optical model uses;
- covariate values must be finite numbers, constant within each patient
  (patient-level, pre-measurement characteristics) and not a copy of the target;
- an empty covariate list declares an intercept-only baseline (training-target
  mean), the reference any model must beat.

The design matrix is built only from the declared covariate columns, so the
baseline cannot see optical features. Fitting, calibration and evaluation reuse
the optical model's partitions, model family, seed and patient-level protocol.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor

from .feature_contract import FORBIDDEN_FEATURE_COLUMNS
from .features import GATED_PROVENANCE_FIELDS, QUANTITATIVE_FEATURE_COLUMNS
from .patient_aggregation import aggregate_by_patient
from .schema import CANONICAL_COLUMNS

RECORD_FIELD = "covariate_baseline"
INTERCEPT_ONLY_MODEL = "intercept_only_training_mean"
# Interval method of paired_patient_comparison: quantiles of the bootstrap
# distribution of the mean paired difference (patients resampled with replacement).
PAIRED_CI_METHOD = "percentile"
# Column names that describe a partition assignment rather than the patient.
SPLIT_COLUMN_NAMES = ("partition", "split", "fold", "set", "subset", "split_group")


@dataclass(frozen=True)
class CovariateBaselineSpec:
    """A covariate baseline as declared in the freeze record.

    The spec validates itself, so a baseline built directly through the Python
    API obeys the same declaration rules as one parsed from a freeze record:
    trimmed, case-insensitively unique names, and exactly one non-empty
    provenance text per covariate.
    """

    covariate_columns: tuple[str, ...]
    provenance: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        if isinstance(self.covariate_columns, str) or not isinstance(
            self.covariate_columns, (list, tuple)
        ):
            raise ValueError("covariate_columns must be a list or tuple ([] = intercept only).")
        columns = tuple(self.covariate_columns)
        for column in columns:
            if not isinstance(column, str) or not column.strip() or column != column.strip():
                raise ValueError("covariate names must be non-empty trimmed strings.")
        if len({_norm(c) for c in columns}) != len(columns):
            raise ValueError("covariate names must be unique.")
        if isinstance(self.provenance, (str, Mapping)) or not isinstance(
            self.provenance, (list, tuple)
        ):
            raise ValueError("provenance must be a sequence of (covariate, text) pairs.")
        pairs = []
        for item in self.provenance:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                raise ValueError("provenance must be a sequence of (covariate, text) pairs.")
            name, text = item
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"provenance of {name!r} must be a non-empty text.")
            pairs.append((name, text.strip()))
        names = [name for name, _ in pairs]
        if len(set(names)) != len(names) or set(names) != set(columns):
            raise ValueError("covariate_provenance must document exactly the declared covariates.")
        by_name = dict(pairs)
        object.__setattr__(self, "covariate_columns", columns)
        object.__setattr__(self, "provenance", tuple((c, by_name[c]) for c in columns))

    @property
    def intercept_only(self) -> bool:
        return not self.covariate_columns

    def provenance_dict(self) -> dict[str, str]:
        return dict(self.provenance)


def _norm(name) -> str:
    return str(name).strip().lower()


def forbidden_covariate_names(optical_feature_columns: Sequence[str] = ()) -> frozenset[str]:
    """Names a covariate may never have (compared case-insensitively)."""
    return frozenset(
        _norm(c) for c in (
            *FORBIDDEN_FEATURE_COLUMNS, *CANONICAL_COLUMNS,
            *GATED_PROVENANCE_FIELDS, *QUANTITATIVE_FEATURE_COLUMNS,
            *SPLIT_COLUMN_NAMES, "feature_error", "sha256",
            *optical_feature_columns,
        )
    )


def parse_covariate_baseline(record: Mapping[str, object]) -> CovariateBaselineSpec | None:
    """Return the declared spec, ``None`` when the record declares no baseline.

    Raises ``ValueError`` on a malformed declaration.
    """
    if RECORD_FIELD not in record or record[RECORD_FIELD] is None:
        return None
    block = record[RECORD_FIELD]
    if not isinstance(block, Mapping):
        raise ValueError(f"{RECORD_FIELD} must be a mapping.")
    unknown = set(block) - {"covariate_columns", "covariate_provenance"}
    if unknown:
        raise ValueError(f"{RECORD_FIELD} has unknown keys: {sorted(map(str, unknown))}.")
    columns = block.get("covariate_columns")
    provenance = block.get("covariate_provenance")
    if not isinstance(columns, (list, tuple)):
        raise ValueError(f"{RECORD_FIELD}.covariate_columns must be a list ([] = intercept only).")
    if not isinstance(provenance, Mapping):
        raise ValueError(f"{RECORD_FIELD}.covariate_provenance must be a mapping.")
    names = []
    for column in columns:
        if not isinstance(column, str) or not column.strip() or column != column.strip():
            raise ValueError(f"{RECORD_FIELD}: covariate names must be non-empty trimmed strings.")
        names.append(column)
    if len({_norm(c) for c in names}) != len(names):
        raise ValueError(f"{RECORD_FIELD}: covariate names must be unique.")
    if set(map(str, provenance)) != set(names):
        raise ValueError(
            f"{RECORD_FIELD}: covariate_provenance must document exactly the declared covariates."
        )
    for name in names:
        text = provenance[name]
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{RECORD_FIELD}: provenance of {name!r} must be a non-empty text.")
    return CovariateBaselineSpec(
        covariate_columns=tuple(names),
        provenance=tuple((name, provenance[name]) for name in names),
    )


def covariate_name_errors(
    covariate_columns: Sequence[str], optical_feature_columns: Sequence[str]
) -> list[str]:
    forbidden = forbidden_covariate_names(optical_feature_columns)
    refused = sorted(c for c in covariate_columns if _norm(c) in forbidden)
    if refused:
        return [
            "Forbidden covariates (identity, target, reference, provenance, ROI/acquisition, "
            f"quality-gate, optical-feature, split or known-leakage column): {refused}"
        ]
    return []


def covariate_value_errors(
    partitions: Mapping[str, pd.DataFrame], covariate_columns: Sequence[str]
) -> list[str]:
    """Check values in every partition; messages carry counts, never identifiers."""
    errors: list[str] = []
    for name, frame in partitions.items():
        missing = [c for c in covariate_columns if c not in frame.columns]
        if missing:
            errors.append(f"{name}: missing covariate columns: {missing}")
            continue
        for column in covariate_columns:
            values = pd.to_numeric(frame[column], errors="coerce").to_numpy(dtype=float)
            bad = int((~np.isfinite(values)).sum())
            if bad:
                errors.append(
                    f"{name}: covariate {column!r} has {bad} missing or non-numeric value(s); "
                    "encode categories numerically and document missing-data handling upstream."
                )
                continue
            per_patient = pd.Series(values, index=frame.index).groupby(
                frame["patient_id"].astype(str).str.strip()
            ).nunique()
            varying = int((per_patient > 1).sum())
            if varying:
                errors.append(
                    f"{name}: covariate {column!r} varies within {varying} patient(s); "
                    "covariates must be patient-level characteristics."
                )
            if "target_value" in frame.columns:
                target = pd.to_numeric(frame["target_value"], errors="coerce").to_numpy(dtype=float)
                if np.array_equal(values, target):
                    errors.append(f"{name}: covariate {column!r} is a copy of target_value.")
    return errors


def covariate_matrix(frame: pd.DataFrame, spec: CovariateBaselineSpec) -> np.ndarray:
    """Design matrix built only from the declared covariates (one zero column if none)."""
    if spec.intercept_only:
        return np.zeros((len(frame), 1), dtype=float)
    return frame[list(spec.covariate_columns)].apply(
        pd.to_numeric, errors="raise"
    ).to_numpy(dtype=float)


def make_covariate_model(spec: CovariateBaselineSpec, model_name: str, models: Mapping[str, object]):
    """Intercept-only: training-target mean. Otherwise the optical model's family.

    Like the optical model, the baseline is fitted on training images, so the
    intercept-only prediction is the mean over training images: a patient with
    more images weighs more. Predictions are then averaged per patient (W5).
    """
    if spec.intercept_only:
        return INTERCEPT_ONLY_MODEL, DummyRegressor(strategy="mean")
    if model_name not in models:
        raise ValueError(f"Unknown baseline model: {model_name}")
    return model_name, models[model_name]


def paired_patient_comparison(
    y_true,
    optical_pred,
    baseline_pred,
    patient_ids,
    *,
    n_bootstrap: int,
    random_seed: int,
    confidence: float = 0.95,
) -> dict[str, object]:
    """Patient-level paired difference of absolute errors (optical - baseline).

    Both prediction vectors are first reduced to one value per patient with the
    same rule as every primary metric; the bootstrap resamples patients. A
    negative difference means the optical model's errors are smaller.

    The interval is a percentile bootstrap: quantiles of the resampled mean
    differences. The result records that method and the seed of the generator.
    """
    y = np.asarray(y_true, dtype=float)
    groups = np.asarray(patient_ids)
    optical = aggregate_by_patient(y, np.asarray(optical_pred, dtype=float), groups)
    baseline = aggregate_by_patient(y, np.asarray(baseline_pred, dtype=float), groups)
    if list(optical.patient_ids) != list(baseline.patient_ids):
        raise ValueError("Optical model and baseline must be evaluated on the same patients.")
    diff = np.abs(optical.y_true - optical.y_pred) - np.abs(baseline.y_true - baseline.y_pred)
    rng = np.random.default_rng(random_seed)
    draws = rng.integers(0, diff.size, size=(n_bootstrap, diff.size))
    boot = diff[draws].mean(axis=1)
    tail = (1.0 - confidence) / 2.0
    return {
        "metric": "absolute_error",
        "difference": "optical_minus_baseline",
        "analysis_unit": "patient",
        "aggregation_rule": optical.rule,
        "n_patients": int(diff.size),
        "mean_difference": float(diff.mean()),
        "ci_lower": float(np.quantile(boot, tail)),
        "ci_upper": float(np.quantile(boot, 1.0 - tail)),
        "confidence": float(confidence),
        "confidence_interval_method": PAIRED_CI_METHOD,
        "n_bootstrap": int(n_bootstrap),
        "random_seed": int(random_seed),
        "interpretation": (
            "Negative: smaller optical errors on these test patients. Descriptive "
            "comparison of two frozen models; not a validation of the data."
        ),
    }
