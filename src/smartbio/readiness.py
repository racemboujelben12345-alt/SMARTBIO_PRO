"""Separate data-integrity and quantitative-eligibility assessment.

This module reports whether a canonical dataset satisfies the contracts needed
to begin a frozen quantitative benchmark. It does not run a model, establish
analytical performance, or claim clinical validity.
"""
from __future__ import annotations

import pandas as pd

from .acquisition import acquisition_gate
from .validator import EXPECTED_UNITS, validate_canonical


REQUIRED_QUANTITATIVE_IDENTITY = {
    "patient_id",
    "image_id",
    "acquisition_id",
}


def assess_quantitative_eligibility(frame: pd.DataFrame) -> dict[str, object]:
    """Evaluate strict target, ROI, acquisition and identity contracts.

    Repeated reference_measurement_id values are allowed because multiple images
    may legitimately share one laboratory measurement. Independence is handled
    by patient/acquisition/sample partition audits, not by requiring one lab ID
    per image.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if frame.empty:
        return {
            "valid": False,
            "status": "FAIL",
            "errors": ["Canonical dataset is empty."],
            "warnings": [],
            "rows_checked": 0,
        }

    missing_identity = REQUIRED_QUANTITATIVE_IDENTITY - set(frame.columns)
    if missing_identity:
        errors.append(
            "Missing quantitative identity columns: "
            + ", ".join(sorted(missing_identity))
        )
    else:
        for column in sorted(REQUIRED_QUANTITATIVE_IDENTITY):
            values = frame[column].astype("string").str.strip()
            if values.isna().any() or values.eq("").any():
                errors.append(
                    f"Quantitative identity field '{column}' contains missing/empty values."
                )

    if "biomarker" not in frame.columns:
        errors.append("Missing biomarker column.")
    else:
        for biomarker, part in frame.groupby("biomarker", dropna=False):
            key = str(biomarker).strip().lower()
            expected_unit = EXPECTED_UNITS.get(key)
            if expected_unit is None:
                errors.append(f"Unsupported biomarker in quantitative gate: {biomarker!r}.")
                continue

            result = validate_canonical(
                part,
                require_target_provenance=True,
                require_roi_provenance=True,
            )
            errors.extend(
                f"{key}: {message}" for message in result["errors"]
            )
            warnings.extend(
                f"{key}: {message}" for message in result["warnings"]
            )

            if "target_unit" in part.columns:
                units = set(part["target_unit"].dropna().astype(str).str.strip())
                if units != {expected_unit}:
                    errors.append(
                        f"{key}: expected only target unit {expected_unit!r}; "
                        f"found {sorted(units)}."
                    )

    for index, row in frame.iterrows():
        result = acquisition_gate(row.to_dict(), quantitative=True)
        if not result["valid"]:
            errors.extend(
                f"row {index}: {message}" for message in result["errors"]
            )
        warnings.extend(
            f"row {index}: {message}" for message in result["warnings"]
        )

    return {
        "valid": not errors,
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "warnings": warnings,
        "rows_checked": int(len(frame)),
    }
