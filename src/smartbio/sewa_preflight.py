"""Fail-closed preflight checks for an authorized local SEWA export."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any

import numpy as np
import pandas as pd

from .dataset_adapters import (
    SEWA_CAMERA_COLUMNS,
    SEWA_MODALITIES,
    SEWA_SOURCE_MODALITIES,
)

_PATIENT_COLUMNS = ("participant_uuid", "patient_uuid", "Patient UUID")
_LAB_HB_COLUMNS = (
    "cbc_hgb_gdl",
    "cbc_hgb_g_dl",
    "haemoglobin_gdl",
    "hemoglobin_gdl",
    "haemoglobin_g_dl",
)
_SURVEY_HB_COLUMNS = (
    "survey_haemoglobin",
    "survey_hemoglobin",
    "survey_hgb_gdl",
)


@dataclass(frozen=True)
class SewaPreflightReport:
    rows: int
    patients: int
    modalities_present: tuple[str, ...]
    modalities_missing: tuple[str, ...]
    target_cbc_available: int
    target_venous_available: int
    target_survey_available: int
    target_survey_only: int
    camera_metadata_available: dict[str, int]
    missing_quantitative_fields: tuple[str, ...]
    passed: bool
    errors: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


REQUIRED_QUANTITATIVE_FIELDS = (
    "device_model",
    "exposure_us",
    "iso",
    "white_balance_mode",
    "working_distance_mm",
    "incidence_angle_deg",
    "illumination",
)


def _nonblank_mask(values: pd.Series) -> pd.Series:
    """Return True only for values that are neither missing nor blank."""
    return (
        values.notna()
        & values.astype("string").str.strip().ne("").fillna(False)
    )


def _finite_numeric_mask(frame: pd.DataFrame, columns: tuple[str, ...]) -> pd.Series:
    """Identify finite numeric targets while explicitly rejecting booleans."""
    mask = pd.Series(False, index=frame.index, dtype=bool)
    for column in columns:
        if column not in frame.columns:
            continue

        raw = frame[column]
        boolean_values = raw.map(
            lambda value: isinstance(value, (bool, np.bool_))
        )
        vals = pd.to_numeric(raw, errors="coerce")
        finite = np.isfinite(vals.to_numpy(dtype=float, na_value=np.nan))
        valid = pd.Series(finite, index=frame.index, dtype=bool) & ~boolean_values
        mask |= valid

    return mask


def preflight_sewa(frame: pd.DataFrame) -> SewaPreflightReport:
    errors: list[str] = []
    if frame.empty:
        return SewaPreflightReport(
            rows=0,
            patients=0,
            modalities_present=(),
            modalities_missing=tuple(SEWA_MODALITIES),
            target_cbc_available=0,
            target_venous_available=0,
            target_survey_available=0,
            target_survey_only=0,
            camera_metadata_available={},
            missing_quantitative_fields=REQUIRED_QUANTITATIVE_FIELDS,
            passed=False,
            errors=("SEWA export is empty.",),
        )
    patient_column = next((c for c in _PATIENT_COLUMNS if c in frame.columns), None)
    if patient_column is None:
        errors.append("Missing participant_uuid / patient_uuid.")
        return SewaPreflightReport(
            rows=len(frame),
            patients=0,
            modalities_present=(),
            modalities_missing=tuple(SEWA_MODALITIES),
            target_cbc_available=0,
            target_venous_available=0,
            target_survey_available=0,
            target_survey_only=0,
            camera_metadata_available={},
            missing_quantitative_fields=REQUIRED_QUANTITATIVE_FIELDS,
            passed=False,
            errors=tuple(errors),
        )

    patients = frame[patient_column].astype("string").str.strip()
    valid_patients = _nonblank_mask(frame[patient_column])
    if not valid_patients.all():
        missing_count = int((~valid_patients).sum())
        errors.append(
            f"Missing or blank patient identity in {missing_count} row(s)."
        )

    present = tuple(
        modality
        for modality, column in SEWA_MODALITIES.items()
        if column in frame.columns and _nonblank_mask(frame[column]).any()
    )
    missing = tuple(m for m in SEWA_MODALITIES if m not in present)

    cbc_mask = _finite_numeric_mask(
        frame, ("cbc_hgb_gdl", "cbc_hgb_g_dl")
    )
    venous_mask = _finite_numeric_mask(
        frame, ("haemoglobin_gdl", "hemoglobin_gdl", "haemoglobin_g_dl")
    )
    survey_mask = _finite_numeric_mask(frame, _SURVEY_HB_COLUMNS)
    any_lab_mask = cbc_mask | venous_mask

    camera_counts = {}
    for modality, column in SEWA_CAMERA_COLUMNS.items():
        flat_prefix = f"cam_{SEWA_SOURCE_MODALITIES[modality]}_"
        candidate_cols = [
            col for col in frame.columns
            if col == column or col.startswith(flat_prefix)
        ]
        camera_counts[modality] = int(
            pd.DataFrame({
                column_name: _nonblank_mask(frame[column_name])
                for column_name in candidate_cols
            }).any(axis=1).sum()
            if candidate_cols
            else 0
        )

    # These are deliberately reported as missing rather than synthesized.
    missing_fields = list(REQUIRED_QUANTITATIVE_FIELDS)
    errors.append(
        "Quantitative acquisition fields require row-level extraction/validation "
        "after canonicalization; preflight does not infer them."
    )

    if not any_lab_mask.any() and not survey_mask.any():
        errors.append("No usable Hb target field found.")

    return SewaPreflightReport(
        rows=len(frame),
        patients=int(patients[valid_patients].nunique(dropna=True)),
        modalities_present=present,
        modalities_missing=missing,
        target_cbc_available=int(cbc_mask.sum()),
        target_venous_available=int(venous_mask.sum()),
        target_survey_available=int(survey_mask.sum()),
        target_survey_only=int((~any_lab_mask & survey_mask).sum()),
        camera_metadata_available=camera_counts,
        missing_quantitative_fields=tuple(missing_fields),
        passed=False,
        errors=tuple(errors),
    )
