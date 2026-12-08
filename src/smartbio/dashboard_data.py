"""Read-only helpers for the local research dashboard (``dashboard/app.py``).

The dashboard only displays artifacts that already exist on disk. These helpers
never compute a metric, never infer where data came from, and never write.

Provenance is shown from the ``data_origin`` label the pipeline itself writes
(see :mod:`smartbio.data_origin`). A report written before that label existed
carries no label: it is shown as ``NOT_RECORDED``, never as real data.

This module does not import Streamlit, so it is tested without the optional
``dashboard`` dependencies.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable, Mapping

import pandas as pd

from .data_origin import MIXED, SYNTHETIC, UNKNOWN, summarize_data_origin
from .readiness import assess_quantitative_eligibility
from .schema import read_canonical_csv

NOT_RECORDED = "NOT_RECORDED"

# Keys that identify a JSON artifact as an experiment report.
EXPERIMENT_KEYS = ("metrics", "results", "freeze_verified", "test_metrics", "evaluation")

# Checked in this order: a negative word wins over a positive one, so that
# "not_eligible" or "development_only" is never shown as a success.
_BAD_TOKENS = ("fail", "error", "blocked", "not_eligible", "not eligible", "ineligible",
               "invalid", "refused", "rejected")
_WARN_TOKENS = ("development_only", "not verified", "not_verified", "unknown", "mixed",
                "synthetic", "not_recorded", "warn", "pending")
_OK_TOKENS = ("pass", "success", "complete", "eligible", "valid")


def discover_files(roots: Iterable[Path], suffixes: Iterable[str]) -> list[Path]:
    """Files under existing ``roots`` with one of ``suffixes``, newest first, no duplicates."""
    suffixes = tuple(s.lower() for s in suffixes)
    found: set[Path] = set()
    for root in roots:
        root = Path(root)
        if root.is_dir():
            found.update(p.resolve() for p in root.rglob("*")
                         if p.is_file() and p.suffix.lower() in suffixes)
    return sorted(found, key=lambda p: (-p.stat().st_mtime, str(p)))


def read_table(path: Path) -> pd.DataFrame:
    """A CSV read with identity columns kept as exact strings (``read_canonical_csv``)."""
    return read_canonical_csv(path)


def read_json(path: Path) -> object | None:
    """Parsed JSON, or ``None`` if the file cannot be read or parsed."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def report_origin(obj: object) -> str:
    """The ``data_origin`` label a JSON artifact carries, or ``NOT_RECORDED``."""
    if isinstance(obj, Mapping):
        value = obj.get("data_origin")
        if isinstance(value, str) and value.strip():
            return value.strip().upper()
    return NOT_RECORDED


def table_origin(frame: pd.DataFrame) -> str:
    """The ``data_origin`` label derived from a table's rows (``summarize_data_origin``)."""
    return str(summarize_data_origin(frame)["data_origin"])


def origin_notice(label: str) -> tuple[str, str]:
    """``(level, message)`` to display next to an artifact; level is ``warning`` or ``error``."""
    if label == SYNTHETIC:
        return ("warning", "SYNTHETIC data: values produced by the software on generated data. "
                           "They are not performance results and say nothing about real patients.")
    if label == MIXED:
        return ("error", "MIXED origin: rows carry different or missing data_origin values. "
                         "Do not interpret these values as real-data results.")
    if label == UNKNOWN:
        return ("warning", "UNKNOWN origin: the rows declare no data_origin. Whether these data "
                           "are real or synthetic is not established by the file itself.")
    if label == NOT_RECORDED:
        return ("error", "Origin NOT RECORDED: this artifact carries no data_origin label (it may "
                         "predate the label). Do not interpret it as a real-data result.")
    return ("warning", f"data_origin declared as {label!r} by the rows; not verified by the "
                       "dashboard. No clinical validation is implied.")


def status_class(value: object) -> str:
    """CSS class for a status badge: ``bad``, ``warn`` or ``ok`` (negative words checked first)."""
    text = str(value).strip().lower()
    if any(token in text for token in _BAD_TOKENS):
        return "bad"
    if any(token in text for token in _WARN_TOKENS):
        return "warn"
    if any(token in text for token in _OK_TOKENS):
        return "ok"
    return "warn"


def report_status(obj: object) -> str:
    """The status a JSON artifact states about itself, or a neutral description."""
    if isinstance(obj, Mapping):
        for key in ("status", "usage_class", "verdict"):
            value = obj.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return "Report available"
    return "JSON artifact"


def is_experiment_report(obj: object) -> bool:
    """True when a JSON artifact has one of the keys of an experiment report."""
    return isinstance(obj, Mapping) and any(key in obj for key in EXPERIMENT_KEYS)


def strict_eligibility(frame: pd.DataFrame) -> dict[str, object]:
    """The project's strict quantitative gate (``assess_quantitative_eligibility``), unchanged."""
    return assess_quantitative_eligibility(frame)


def exact_duplicate_groups(frame: pd.DataFrame) -> pd.DataFrame:
    """Groups of readable images with identical SHA-256 content.

    Columns: ``sha256``, ``images``, ``patients``. Only groups of two or more
    images are returned. Unreadable or missing files are skipped.
    """
    columns = ["sha256", "images", "patients"]
    if "image_path" not in frame or "patient_id" not in frame:
        return pd.DataFrame(columns=columns)
    rows = []
    for image_path, patient_id in frame[["image_path", "patient_id"]].itertuples(index=False):
        path = Path(str(image_path))
        if not path.is_file():
            continue
        try:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            continue
        rows.append((digest, str(patient_id)))
    if not rows:
        return pd.DataFrame(columns=columns)
    hashes = pd.DataFrame(rows, columns=["sha256", "patient_id"])
    groups = (hashes.groupby("sha256")
              .agg(images=("patient_id", "size"), patients=("patient_id", "nunique"))
              .reset_index())
    return groups[groups["images"] > 1].reset_index(drop=True)[columns]
