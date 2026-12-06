"""Descriptive, non-quantitative audit of the local NeoJaundice dataset.

Runs the existing provenance-preserving adapter, then reports aggregate counts
only (no patient-level rows), so the summary can be shared safely. It does not
train or evaluate a model and does not relax any quantitative gate.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import re
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from .dataset_adapters import adapt_neojaundice
from .readiness import assess_quantitative_eligibility

CSV_NAME = "chd_jaundice_published_2.csv"


def load_neojaundice_csv(path) -> pd.DataFrame:
    """Read identity columns as strings so leading zeros are preserved."""
    return pd.read_csv(path, dtype={"patient_id": "string", "image_idx": "string"})


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _describe(series: pd.Series) -> dict[str, float | int]:
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return {"n": 0}
    return {
        "n": int(s.size), "mean": round(float(s.mean()), 3), "std": round(float(s.std()), 3),
        "min": float(s.min()), "median": float(s.median()), "max": float(s.max()),
    }


def _generic(message: str) -> str:
    message = re.sub(r"^row \d+: ", "", message)
    return re.sub(r"\d+", "N", message)


def audit_neojaundice(csv_path, images_dir, *, canonical_output=None) -> dict[str, object]:
    raw = load_neojaundice_csv(csv_path)
    canonical = adapt_neojaundice(raw, images_dir=images_dir)
    if canonical_output:
        Path(canonical_output).parent.mkdir(parents=True, exist_ok=True)
        canonical.to_csv(canonical_output, index=False)

    patients = raw["patient_id"].astype(str).str.strip()
    images = raw["image_idx"].astype(str).str.strip()
    prefix_match = (images.str.split("-").str[0] == patients)
    suffixes = images.str.extract(r"-(\d+)\.[A-Za-z]+$")[0]

    per_patient = raw.groupby("patient_id")
    target_col = "blood(mg/dL)"
    consistent_target = bool((per_patient[target_col].nunique(dropna=False) == 1).all())

    report: dict[str, object] = {
        "rows": int(len(raw)),
        "patients": int(patients.nunique()),
        "images_per_patient": {str(k): int(v) for k, v in Counter(per_patient.size()).items()},
        "image_suffix_counts": {str(k): int(v) for k, v in suffixes.value_counts(dropna=False).items()},
        "filename_prefix_matches_patient_id": bool(prefix_match.all()),
        "target_constant_within_patient": consistent_target,
        "target_mg_dl": _describe(raw[target_col]),
        "target_zero_rows": int((pd.to_numeric(raw[target_col], errors="coerce") == 0).sum()),
        "missing_values_per_column": {c: int(v) for c, v in raw.isna().sum().items() if v},
    }
    for col in ("gestational_age", "age(day)", "weight"):
        if col in raw.columns:
            report[f"{col}_summary"] = _describe(raw[col])
    if "gender" in raw.columns:
        report["gender_counts"] = {str(k): int(v) for k, v in raw["gender"].value_counts(dropna=False).items()}

    if "Treatment" in raw.columns:
        t = pd.to_numeric(raw["Treatment"], errors="coerce")
        y = pd.to_numeric(raw[target_col], errors="coerce")
        report["treatment_counts"] = {str(k): int(v) for k, v in t.value_counts(dropna=False).items()}
        report["treatment_equals_target_gt_12_9"] = bool(((y > 12.9).astype(int) == t).all())

    hashes: list[str] = []
    shapes: Counter = Counter()
    unreadable = 0
    for path in canonical["image_path"]:
        p = Path(path)
        hashes.append(_sha256(p))
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is None:
            unreadable += 1
        else:
            shapes[f"{img.shape[1]}x{img.shape[0]}"] += 1
    hash_counts = Counter(hashes)
    dup_groups = [h for h, n in hash_counts.items() if n > 1]
    dup_cross_patient = 0
    if dup_groups:
        by_hash = pd.DataFrame({"h": hashes, "p": canonical["patient_id"].values})
        dup_cross_patient = int(sum(by_hash[by_hash.h == h].p.nunique() > 1 for h in dup_groups))
    report.update({
        "unreadable_images": unreadable,
        "image_dimensions": dict(shapes.most_common(10)),
        "exact_duplicate_groups": len(dup_groups),
        "exact_duplicate_groups_across_patients": dup_cross_patient,
    })

    gate = assess_quantitative_eligibility(canonical)
    report["quantitative_gate"] = {
        "status": gate["status"],
        "error_types": dict(Counter(_generic(e) for e in gate["errors"]).most_common(15)),
    }
    report["usage_class"] = (
        "quantitative_eligible" if gate["valid"] else "development_only (quantitative gate FAIL)"
    )
    return report
