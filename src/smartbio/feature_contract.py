"""Fail-closed contract on feature tables before any model is fitted.

A model may only see features that came out of the quality-gated path:
every row passed optical quality control, no row carries a feature error,
all partitions share one calibration state, and no identity, target,
provenance or known-leakage column is used as a model input.
"""
from __future__ import annotations

from typing import Mapping, Sequence

import pandas as pd

from .features import GATED_PROVENANCE_FIELDS

IDENTITY_AND_TARGET_COLUMNS = (
    "patient_id", "image_id", "acquisition_id", "reference_measurement_id",
    "image_path", "source_dataset", "biomarker", "target_value", "target_unit",
    "target_source", "reference_method", "reference_type", "target_time_delta_min",
)
# Source columns known to encode the target (NeoJaundice: Treatment == TSB > 12.9).
KNOWN_LEAKAGE_COLUMNS = ("treatment", "blood(mg/dl)")

FORBIDDEN_FEATURE_COLUMNS = frozenset(
    c.lower() for c in (
        *IDENTITY_AND_TARGET_COLUMNS, *GATED_PROVENANCE_FIELDS,
        "feature_error", *KNOWN_LEAKAGE_COLUMNS,
    )
)
ALLOWED_CALIBRATION_STATUS = {"calibrated", "uncalibrated"}


def _text(value) -> str | None:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    return text or None


def validate_feature_table(
    partitions: Mapping[str, pd.DataFrame],
    feature_columns: Sequence[str],
    *,
    calibration_id: str = "none",
) -> list[str]:
    """Return contract errors; an empty list means the tables may be modelled.

    ``calibration_id`` is the experiment-level declaration: it must be "none"
    for uncalibrated features and equal the rows' calibration_id otherwise.
    """
    errors: list[str] = []

    forbidden = sorted(c for c in feature_columns if str(c).strip().lower() in FORBIDDEN_FEATURE_COLUMNS)
    if forbidden:
        errors.append(
            "Forbidden model input columns (identity, target, provenance or known "
            f"leakage): {forbidden}"
        )

    calibration_states: set[tuple[str | None, str | None]] = set()
    for name, frame in partitions.items():
        if "quality_status" not in frame.columns:
            errors.append(f"{name}: quality_status column is required (use the quality-gated feature path).")
        else:
            status = frame["quality_status"].map(_text)
            failed = int((status != "PASS").sum())
            if failed:
                errors.append(f"{name}: {failed} row(s) did not pass optical quality control.")

        if "feature_error" in frame.columns:
            with_error = int(frame["feature_error"].map(_text).notna().sum())
            if with_error:
                errors.append(f"{name}: {with_error} row(s) carry a feature_error.")

        if "calibration_status" not in frame.columns:
            errors.append(f"{name}: calibration_status column is required.")
            continue
        cal_ids = frame["calibration_id"].map(_text) if "calibration_id" in frame.columns \
            else pd.Series([None] * len(frame), index=frame.index)
        for status, cal_id in zip(frame["calibration_status"].map(_text), cal_ids):
            calibration_states.add((status, cal_id))

    for status, cal_id in sorted(calibration_states, key=str):
        if status not in ALLOWED_CALIBRATION_STATUS:
            errors.append(f"Unsupported calibration_status: {status!r}.")
        elif status == "uncalibrated" and cal_id is not None:
            errors.append(f"Uncalibrated rows must not carry a calibration_id (found {cal_id!r}).")
        elif status == "calibrated" and cal_id is None:
            errors.append("Calibrated rows must carry a calibration_id.")

    if len(calibration_states) > 1:
        errors.append(
            "All partitions must share one calibration state; found "
            f"{sorted(calibration_states, key=str)}."
        )
    elif len(calibration_states) == 1:
        status, cal_id = next(iter(calibration_states))
        declared = _text(calibration_id)
        if status == "uncalibrated" and (declared or "none").lower() != "none":
            errors.append(
                f"Experiment declares calibration_id={declared!r} but the features are uncalibrated."
            )
        if status == "calibrated" and declared != cal_id:
            errors.append(
                f"Experiment declares calibration_id={declared!r} but the features use {cal_id!r}."
            )

    return errors
