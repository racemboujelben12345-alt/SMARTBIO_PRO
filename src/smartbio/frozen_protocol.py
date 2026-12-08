"""Executable, fail-closed validation for frozen benchmark records."""
from __future__ import annotations

import hashlib
import math
import numbers
import re

import numpy as np
from pathlib import Path
from typing import Mapping

import pandas as pd

from .data_origin import summarize_data_origin_sources
from .validator import EXPECTED_UNITS


IDENTITY_COLUMNS = ("patient_id", "acquisition_id", "image_id")
CANONICAL_REQUIRED_COLUMNS = (
    "patient_id", "acquisition_id", "image_id", "biomarker",
    "target_unit", "target_value",
)
PARTITIONS = ("train", "calibration", "test")
REQUIRED_RECORD_FIELDS = (
    "biomarker", "target_unit", "dataset_name", "dataset_version",
    "dataset_source_and_license", "canonical_table_sha256",
    "development_partition_sha256", "calibration_partition_sha256",
    "frozen_test_partition_sha256", "roi_contract", "ordered_feature_columns",
    "preprocessing_and_quality_gate_version", "model_and_hyperparameters",
    "calibration_artifact_identity", "uncertainty_configuration",
    "random_seed", "software_commit", "environment_record",
    "analysis_plan", "runtime_manifest_hash",
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def sha256_file(path: str | Path) -> str:
    """Return the SHA-256 digest of a file without modifying it."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _nonempty(value: object) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, dict, set)):
        return bool(value)
    try:
        # pandas may return either bool or numpy.bool_ for scalar null checks.
        missing = pd.isna(value)
        if isinstance(missing, (bool, np.bool_)) and bool(missing):
            return False
    except (TypeError, ValueError):
        pass
    if isinstance(value, numbers.Real):
        try:
            if not math.isfinite(float(value)):
                return False
        except (TypeError, ValueError, OverflowError):
            return False
    return True


def _clean_identity(frame: pd.DataFrame, column: str) -> pd.Series:
    """Normalize an identity column without turning nulls into the string 'nan'."""
    return frame[column].astype("string").str.strip()


def _validate_partition_membership(
    canonical: pd.DataFrame,
    partitions: Mapping[str, pd.DataFrame],
    biomarker: str,
    unit: str,
    errors: list[str],
) -> None:
    """Require every partition row to resolve to one canonical image record."""
    missing = set(CANONICAL_REQUIRED_COLUMNS) - set(canonical.columns)
    if missing:
        errors.append(
            f"Canonical table missing required membership columns: {sorted(missing)}."
        )
        return

    canonical_frame = canonical.copy()
    for column in ("patient_id", "acquisition_id", "image_id", "biomarker", "target_unit"):
        canonical_frame[column] = _clean_identity(canonical_frame, column)

    for column in ("patient_id", "acquisition_id", "image_id", "biomarker", "target_unit"):
        values = canonical_frame[column]
        if values.isna().any() or values.eq("").any():
            errors.append(f"Canonical table has missing/empty {column} values.")

    canonical_image_ids = canonical_frame["image_id"]
    if canonical_image_ids.duplicated().any():
        duplicates = canonical_image_ids[canonical_image_ids.duplicated(keep=False)]
        errors.append(
            "Canonical table contains duplicate image_id values: "
            f"{sorted(duplicates.dropna().astype(str).unique().tolist())[:10]}."
        )
        return

    canonical_targets = pd.to_numeric(
        canonical_frame["target_value"], errors="coerce"
    )
    if canonical_targets.isna().any():
        errors.append("Canonical table has missing/non-numeric target_value values.")

    if not canonical_frame["biomarker"].dropna().eq(biomarker).all():
        errors.append("Canonical table biomarker does not match the freeze record.")
    if not canonical_frame["target_unit"].dropna().eq(unit).all():
        errors.append("Canonical table target_unit does not match the freeze record.")

    if canonical_image_ids.isna().any() or canonical_image_ids.eq("").any():
        return

    canonical_index = canonical_frame.set_index("image_id", drop=False)
    canonical_ids = set(canonical_index.index.dropna().astype(str))

    for partition_name, partition in partitions.items():
        partition_ids = _clean_identity(partition, "image_id")
        unknown = sorted(set(partition_ids.dropna().astype(str)) - canonical_ids)
        if unknown:
            errors.append(
                f"{partition_name} partition contains image_id values absent "
                f"from the canonical table: {unknown[:10]}."
            )

        matched_mask = partition_ids.isin(canonical_index.index)
        if not matched_mask.any():
            continue
        matched = partition.loc[matched_mask].copy()
        matched_ids = partition_ids.loc[matched_mask]
        canonical_rows = canonical_index.loc[matched_ids.astype(str)].reset_index(drop=True)

        for column in ("patient_id", "acquisition_id", "biomarker", "target_unit"):
            partition_values = _clean_identity(matched, column).reset_index(drop=True)
            canonical_values = _clean_identity(canonical_rows, column).reset_index(drop=True)
            mismatch = partition_values.ne(canonical_values) | partition_values.isna()
            if mismatch.any():
                errors.append(
                    f"{partition_name} partition {column} values do not match "
                    "the canonical table for their image_id."
                )

        if "target_value" in matched.columns:
            partition_targets = pd.to_numeric(
                matched["target_value"], errors="coerce"
            ).reset_index(drop=True)
            canonical_values = pd.to_numeric(
                canonical_rows["target_value"], errors="coerce"
            ).reset_index(drop=True)
            equal = (
                partition_targets.notna()
                & canonical_values.notna()
                & (partition_targets - canonical_values).abs().le(1e-12)
            )
            if not equal.all():
                errors.append(
                    f"{partition_name} partition target_value values do not "
                    "match the canonical table for their image_id."
                )


UNCOMMITTED_MARKER = "UNCOMMITTED"
NOT_A_CHECKOUT_MARKER = "unknown (not a git checkout)"


def software_state_errors(record: Mapping[str, object]) -> list[str]:
    """A freeze binds data to code: refuse a record whose code was not committed.

    The record states its own software state: ``software_tree_clean`` false, or
    a ``software_commit`` carrying the markers written by a record builder for
    uncommitted or unversioned code. Records without these markers are judged
    as before.
    """
    errors = []
    commit = str(record.get("software_commit", "") or "")
    if record.get("software_tree_clean") is False or UNCOMMITTED_MARKER.lower() in commit.lower():
        errors.append(
            "software_commit does not identify the code that produced the record: "
            "the working tree had uncommitted or untracked files. Commit, then rebuild the record."
        )
    if commit.strip().lower().startswith(NOT_A_CHECKOUT_MARKER):
        errors.append("software_commit is unknown: the code is not in a git checkout.")
    return errors


def validate_frozen_benchmark_record(
    record: Mapping[str, object],
    *,
    canonical_path: str | Path,
    partition_paths: Mapping[str, str | Path],
) -> dict[str, object]:
    """Validate freeze metadata, hashes, canonical membership and split separation.

    The function audits only the supplied artifacts. It does not train a model,
    evaluate predictions, or unlock benchmark execution.
    """
    errors: list[str] = []
    missing = [key for key in REQUIRED_RECORD_FIELDS if key not in record or not _nonempty(record[key])]
    if missing:
        errors.append(f"Missing/empty freeze-record fields: {missing}")
    errors.extend(software_state_errors(record))

    biomarker = str(record.get("biomarker", "")).strip().lower()
    unit = str(record.get("target_unit", "")).strip()
    expected_unit = EXPECTED_UNITS.get(biomarker)
    if expected_unit is None:
        errors.append(f"Unsupported biomarker: {biomarker!r}.")
    elif unit != expected_unit:
        errors.append(f"Unit mismatch for {biomarker}: expected {expected_unit!r}, got {unit!r}.")

    # W3: an optional covariate-only baseline must be well-formed and leak-free.
    from .covariate_baseline import covariate_name_errors, parse_covariate_baseline
    try:
        covariate_spec = parse_covariate_baseline(record)
    except ValueError as exc:
        errors.append(str(exc))
    else:
        if covariate_spec is not None:
            optical = record.get("ordered_feature_columns")
            optical = [str(c) for c in optical] if isinstance(optical, (list, tuple)) else []
            errors.extend(covariate_name_errors(covariate_spec.covariate_columns, optical))

    if set(partition_paths) != set(PARTITIONS):
        errors.append(f"Exactly these partition paths are required: {list(PARTITIONS)}.")

    canonical_hash = str(record.get("canonical_table_sha256", "")).strip().lower()
    canonical_exists = Path(canonical_path).is_file()
    if not SHA256_RE.fullmatch(canonical_hash):
        errors.append("canonical_table_sha256 must be a 64-character hexadecimal SHA-256.")
    elif canonical_exists:
        actual = sha256_file(canonical_path)
        if actual != canonical_hash:
            errors.append("Canonical table SHA-256 does not match the freeze record.")
    else:
        errors.append(f"Canonical table file not found: {canonical_path}")

    partition_hash_fields = {
        "train": "development_partition_sha256",
        "calibration": "calibration_partition_sha256",
        "test": "frozen_test_partition_sha256",
    }

    frames: dict[str, pd.DataFrame] = {}
    for name in PARTITIONS:
        path = partition_paths.get(name)
        if path is None or not Path(path).is_file():
            errors.append(f"{name} partition file is missing.")
            continue
        expected_hash = str(record.get(partition_hash_fields[name], "")).strip().lower()
        if not SHA256_RE.fullmatch(expected_hash):
            errors.append(f"{name} partition hash must be a 64-character hexadecimal SHA-256.")
        elif sha256_file(path) != expected_hash:
            errors.append(f"{name} partition SHA-256 does not match the freeze record.")
        try:
            frame = pd.read_csv(path, dtype={column: "string" for column in IDENTITY_COLUMNS})
        except Exception as exc:
            errors.append(f"Could not read {name} partition: {exc}")
            continue
        if frame.empty:
            errors.append(f"{name} partition is empty.")
            continue
        missing_ids = (set(IDENTITY_COLUMNS) | {"biomarker", "target_unit", "target_value"}) - set(frame.columns)
        if missing_ids:
            errors.append(
                f"{name} partition missing required identity/target columns: "
                f"{sorted(missing_ids)}."
            )
            continue
        for column in IDENTITY_COLUMNS:
            values = _clean_identity(frame, column)
            if values.isna().any() or values.eq("").any():
                errors.append(f"{name} partition has missing/empty {column} values.")
        image_ids = _clean_identity(frame, "image_id")
        if image_ids.duplicated().any():
            errors.append(f"{name} partition contains duplicate image_id values.")
        if not (frame["biomarker"].astype(str).str.strip().str.lower() == biomarker).all():
            errors.append(f"{name} partition biomarker does not match the freeze record.")
        if not (frame["target_unit"].astype(str).str.strip() == unit).all():
            errors.append(f"{name} partition target_unit does not match the freeze record.")
        frames[name] = frame

    canonical = None
    if canonical_exists and len(frames) == len(PARTITIONS):
        try:
            canonical = pd.read_csv(
                canonical_path, dtype={column: "string" for column in IDENTITY_COLUMNS}
            )
        except Exception as exc:
            errors.append(f"Could not read canonical table: {exc}")
        else:
            _validate_partition_membership(canonical, frames, biomarker, unit, errors)

    if len(frames) == len(PARTITIONS):
        for i, left in enumerate(PARTITIONS):
            for right in PARTITIONS[i + 1:]:
                for column in IDENTITY_COLUMNS:
                    a = set(_clean_identity(frames[left], column).dropna())
                    b = set(_clean_identity(frames[right], column).dropna())
                    overlap = a & b
                    if overlap:
                        errors.append(
                            f"{column} overlap between {left} and {right}: "
                            f"{sorted(map(str, overlap))[:10]}."
                        )

    # Label derived from the audited files; it changes no check above. A file
    # that was not read is passed as None, so the label cannot be one value.
    sources = {"canonical": canonical}
    sources.update({name: frames.get(name) for name in PARTITIONS})
    origin = summarize_data_origin_sources(sources)

    return {
        **origin,
        "valid": not errors,
        "status": "PASS" if not errors else "FAIL",
        "errors": errors,
        "biomarker": biomarker or None,
        "target_unit": unit or None,
        "partitions_checked": sorted(frames),
        "benchmark_status": "NOT_RUN",
        "execution_enabled": False,
        "note": "Freeze audit only; no model fitting or frozen-test evaluation was performed.",
    }
