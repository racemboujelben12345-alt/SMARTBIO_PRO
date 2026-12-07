"""Explicit, auditable exclusion of image content from a canonical dataset.

The manifest identifies file *content* by SHA-256, never by patient. An entry
excludes every copy of that content: no patient is ever chosen as the owner of
a conflicting image. Original files are never modified or deleted; excluded
rows are only filtered out of the in-memory table.

Reports produced here are aggregate counts only (no patient IDs, no hashes).
"""
from __future__ import annotations

from datetime import date
import re

import pandas as pd

from .audit import cross_patient_duplicate_groups, inventory

MANIFEST_COLUMNS = ("sha256", "status", "reason", "date_recorded", "expected_copies")
OPTIONAL_COLUMNS = ("notes",)
STATUSES = ("confirmed_exclusion", "under_investigation")
REASONS = ("cross_patient_exact_duplicate",)
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class ExclusionManifestError(ValueError):
    """The manifest is malformed or does not match the dataset."""


def load_exclusion_manifest(path) -> pd.DataFrame:
    """Read and validate a manifest; raise with every problem found."""
    try:
        manifest = pd.read_csv(path, dtype="string", keep_default_na=False)
    except Exception as exc:  # unreadable/empty file
        raise ExclusionManifestError(f"Cannot read exclusion manifest: {exc}") from exc

    errors: list[str] = []
    columns = list(manifest.columns)
    missing = [c for c in MANIFEST_COLUMNS if c not in columns]
    unknown = [c for c in columns if c not in MANIFEST_COLUMNS + OPTIONAL_COLUMNS]
    if missing:
        errors.append(f"missing columns: {missing}")
    if unknown:
        errors.append(f"unknown columns: {unknown}")
    if errors:
        raise ExclusionManifestError("Invalid exclusion manifest: " + "; ".join(errors))

    manifest = manifest.apply(lambda s: s.str.strip())
    for i, row in enumerate(manifest.itertuples(index=False), start=2):  # line 1 = header
        where = f"line {i}"
        if not _SHA256.match(row.sha256 or ""):
            errors.append(f"{where}: sha256 must be 64 lowercase hex characters")
        if row.status not in STATUSES:
            errors.append(f"{where}: status must be one of {list(STATUSES)}")
        if row.reason not in REASONS:
            errors.append(f"{where}: reason must be one of {list(REASONS)}")
        try:
            recorded = date.fromisoformat(row.date_recorded)
            if recorded > date.today():
                errors.append(f"{where}: date_recorded is in the future")
        except (TypeError, ValueError):
            errors.append(f"{where}: date_recorded must be an ISO date (YYYY-MM-DD)")
        if not (row.expected_copies or "").isdigit() or int(row.expected_copies) < 2:
            errors.append(f"{where}: expected_copies must be an integer >= 2")
    duplicated = manifest["sha256"][manifest["sha256"].duplicated()]
    if not duplicated.empty:
        errors.append(f"{len(duplicated)} sha256 value(s) listed more than once")
    if errors:
        raise ExclusionManifestError("Invalid exclusion manifest: " + "; ".join(errors))
    manifest["expected_copies"] = manifest["expected_copies"].astype(int)
    return manifest


def apply_exclusions(inv: pd.DataFrame, manifest: pd.DataFrame) -> tuple[pd.Series, dict]:
    """Check the manifest against hashed files; return (excluded mask, summary).

    ``inv`` needs ``sha256`` and ``patient_id``. Every entry must match the
    dataset exactly (known hash, exact copy count, genuinely cross-patient),
    otherwise the whole manifest is refused.
    """
    groups = inv[inv["sha256"].notna()].groupby("sha256").agg(
        copies=("patient_id", "size"),
        patients=("patient_id", lambda s: s.astype("string").str.strip().nunique()),
    )
    errors: list[str] = []
    for i, row in enumerate(manifest.itertuples(index=False), start=2):
        if row.sha256 not in groups.index:
            errors.append(f"line {i}: hash not found in the dataset files")
            continue
        found = groups.loc[row.sha256]
        if int(found["copies"]) != row.expected_copies:
            errors.append(
                f"line {i}: expected {row.expected_copies} copies, found {int(found['copies'])}"
            )
        if row.reason == "cross_patient_exact_duplicate" and int(found["patients"]) < 2:
            errors.append(f"line {i}: content is not shared by more than one patient (ambiguous entry)")
    if errors:
        raise ExclusionManifestError("Exclusion manifest does not match the dataset: " + "; ".join(errors))

    excluded = inv["sha256"].isin(set(manifest["sha256"]))
    status_of = dict(zip(manifest["sha256"], manifest["status"]))
    reason_of = dict(zip(manifest["sha256"], manifest["reason"]))
    excluded_hashes = inv.loc[excluded, "sha256"]
    summary = {
        "manifest_entries": int(len(manifest)),
        "excluded_groups": int(excluded_hashes.nunique()),
        "excluded_images": int(excluded.sum()),
        "excluded_images_by_status": {
            s: int(excluded_hashes.map(status_of).eq(s).sum()) for s in STATUSES
        },
        "excluded_images_by_reason": {
            r: int(excluded_hashes.map(reason_of).eq(r).sum()) for r in REASONS
        },
    }
    return excluded, summary


WITHIN_PATIENT_POLICIES = ("deduplicate", "exclude_patients", "keep")


def _patient_key(inv: pd.DataFrame) -> pd.Series:
    return inv["patient_id"].astype("string").str.strip()


def within_patient_duplicate_patients(inv: pd.DataFrame) -> set[str]:
    """Patients holding the same image content more than once (exact SHA-256)."""
    x = inv[inv["sha256"].notna()]
    if x.empty:
        return set()
    sizes = x.assign(_patient=_patient_key(x)).groupby(["_patient", "sha256"]).size()
    return {str(patient) for patient, _ in sizes[sizes > 1].index}


def apply_within_patient_policy(
    df: pd.DataFrame, inv: pd.DataFrame, policy: str
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Resolve repeated content inside one patient, in memory only.

    Repeated copies are pseudo-replicates, not independent images: they would
    be weighted twice in training and in the patient's mean prediction.

    - ``deduplicate``: keep one row per (patient, content), the one with the
      smallest image_id (image_path when there is no image_id);
    - ``exclude_patients``: drop every row of each affected patient
      (sensitivity analysis);
    - ``keep``: change nothing; only count (descriptive audits).

    Never touches files or the exclusion manifest. Summary holds counts only.
    """
    if policy not in WITHIN_PATIENT_POLICIES:
        raise ValueError(f"within-patient duplicate policy must be one of {list(WITHIN_PATIENT_POLICIES)}.")
    patients = within_patient_duplicate_patients(inv)
    patient = _patient_key(inv)
    affected = patient.isin(patients)
    hashed = inv["sha256"].notna()
    order_column = "image_id" if "image_id" in inv.columns else "image_path"
    order = inv[order_column].astype("string")
    keyed = pd.DataFrame({"patient": patient, "sha": inv["sha256"], "order": order}, index=inv.index)
    repeated = hashed & keyed.duplicated(["patient", "sha"], keep=False)
    first = keyed[repeated].sort_values("order").drop_duplicates(["patient", "sha"]).index
    extra_copies = repeated & ~inv.index.isin(first)

    if policy == "deduplicate":
        drop = extra_copies
    elif policy == "exclude_patients":
        drop = affected
    else:
        drop = pd.Series(False, index=inv.index)
    summary = {
        "within_patient_duplicate_policy": policy,
        "within_patient_duplicate_groups": int(keyed[repeated].drop_duplicates(["patient", "sha"]).shape[0]),
        "within_patient_affected_patients": int(len(patients)),
        "within_patient_rows_removed": int(drop.sum()),
        "within_patient_patients_removed": int(len(patients)) if policy == "exclude_patients" else 0,
    }
    return df.loc[~drop], inv.loc[~drop], summary


def prepare_rows(
    df: pd.DataFrame,
    manifest_path=None,
    *,
    require_readable: bool = True,
    require_no_conflicts: bool = True,
    within_patient_duplicates: str = "deduplicate",
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Hash images, apply an optional manifest, and enforce the conflict guard.

    Then resolves content repeated inside one patient with
    ``within_patient_duplicates`` (see ``apply_within_patient_policy``).

    Returns (kept rows, inventory of kept rows, aggregate summary). Raises
    ValueError (ExclusionManifestError for manifest problems) instead of
    silently dropping anything.
    """
    if within_patient_duplicates not in WITHIN_PATIENT_POLICIES:
        raise ValueError(f"within-patient duplicate policy must be one of {list(WITHIN_PATIENT_POLICIES)}.")
    inv = inventory(df)
    inv.index = df.index
    unreadable = int((~inv["readable"].astype(bool)).sum())
    if require_readable and unreadable:
        raise ValueError(
            f"{unreadable} image(s) are missing or unreadable; run the audit and resolve them first."
        )
    before = int(len(cross_patient_duplicate_groups(inv)))

    summary: dict = {"manifest": "none", "excluded_groups": 0, "excluded_images": 0}
    if manifest_path is not None:
        excluded, applied = apply_exclusions(inv, load_exclusion_manifest(manifest_path))
        summary = {"manifest": "applied", **applied}
        df, inv = df.loc[~excluded], inv.loc[~excluded]

    after = int(len(cross_patient_duplicate_groups(inv)))
    summary["cross_patient_duplicate_groups_before"] = before
    summary["cross_patient_duplicate_groups_unresolved"] = after
    if require_no_conflicts and after:
        raise ValueError(
            f"{after} identical image(s) are assigned to more than one patient and are "
            "not resolved in an exclusion manifest; a patient-level split cannot prevent "
            "leakage."
        )
    df, inv, within = apply_within_patient_policy(df, inv, within_patient_duplicates)
    summary.update(within)
    summary["rows_kept"] = int(len(df))
    return df, inv, summary


def draft_manifest(df: pd.DataFrame, *, today: date | None = None) -> pd.DataFrame:
    """List every unresolved cross-patient conflict as 'under_investigation'.

    The draft never decides ownership; a reviewer may later change the status
    to 'confirmed_exclusion'. Both statuses exclude all copies.
    """
    inv = inventory(df)
    groups = cross_patient_duplicate_groups(inv)
    recorded = (today or date.today()).isoformat()
    return pd.DataFrame({
        "sha256": groups["sha256"],
        "status": "under_investigation",
        "reason": "cross_patient_exact_duplicate",
        "date_recorded": recorded,
        "expected_copies": groups["n_images"].astype(int),
        "notes": "",
    }, columns=list(MANIFEST_COLUMNS + OPTIONAL_COLUMNS))
