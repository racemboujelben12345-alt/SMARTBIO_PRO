"""Local ingestion helpers for authorized SmartBio dataset exports.

This module deliberately operates on files already present on disk. It does not
download gated datasets, infer missing acquisition metadata, or redistribute
source data.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import tempfile

import pandas as pd

from .dataset_adapters import (
    adapt_neojaundice,
    adapt_sewa_metadata,
    adapt_yakimov_metadata,
    adapt_yakimov_roi_annotations,
)
from .output_policy import validate_output_paths


def load_metadata_table(
    path: str | Path,
    *,
    csv_dtype: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Load a local CSV, JSONL/JSON, or Parquet metadata export."""
    source = Path(path)

    if not source.exists():
        raise FileNotFoundError(f"Metadata file not found: {source}")

    suffix = source.suffix.lower()

    if suffix == ".parquet":
        return pd.read_parquet(source)

    if suffix == ".csv":
        return pd.read_csv(source, dtype=csv_dtype)

    if suffix in {".json", ".jsonl"}:
        return pd.read_json(source, lines=suffix == ".jsonl")

    raise ValueError(
        f"Unsupported metadata format: {suffix or '<none>'}. "
        "Use .parquet, .csv, .json, or .jsonl."
    )


def ingest_sewa_local(
    metadata_path: str | Path,
    *,
    output_path: str | Path,
    target_kind: str = "auto",
    modalities: tuple[str, ...] = (
        "conjunctiva",
        "fingernails_open",
        "fingernails_closed",
        "tongue",
    ),
) -> pd.DataFrame:
    """Convert an authorized local SEWA export into canonical metadata."""
    (destination,) = validate_output_paths(
        [output_path],
        command="SEWA INGESTION",
    )
    raw = load_metadata_table(metadata_path)
    canonical = adapt_sewa_metadata(
        raw,
        modalities=modalities,
        target_kind=target_kind,
    )

    if canonical.empty:
        raise ValueError(
            "SEWA ingestion produced zero canonical records. "
            "Check image paths and Hb/reference fields."
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    canonical.to_csv(destination, index=False)

    return canonical


def ingest_neojaundice_local(
    metadata_path: str | Path,
    *,
    images_dir: str | Path,
    output_path: str | Path,
) -> pd.DataFrame:
    """Convert a local NeoJaundice export into canonical metadata."""
    raw = load_metadata_table(
        metadata_path,
        csv_dtype={"patient_id": "string"},
    )

    canonical = adapt_neojaundice(
        raw,
        images_dir=images_dir,
    )

    if canonical.empty:
        raise ValueError(
            "NeoJaundice ingestion produced zero canonical records. "
            "Check the metadata CSV and images directory."
        )

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    canonical.to_csv(destination, index=False)

    return canonical

def ingest_yakimov_local(
    metadata_path: str | Path,
    *,
    images_dir: str | Path,
    output_dir: str | Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Write Yakimov canonical metadata and ROI annotations as one output set.

    The final directory is published only after both CSV files have been
    written successfully. Existing output directories are never overwritten.
    """
    destination = Path(output_dir)

    if destination.is_symlink() or destination.exists():
        raise FileExistsError(
            f"Yakimov output directory already exists; refusing to overwrite: "
            f"{destination}"
        )

    raw = load_metadata_table(
        metadata_path,
        csv_dtype={"PATIENT_ID": "string"},
    )

    canonical = adapt_yakimov_metadata(raw, images_dir=images_dir)
    roi_annotations = adapt_yakimov_roi_annotations(
        raw,
        images_dir=images_dir,
    )

    if canonical.empty or roi_annotations.empty:
        raise ValueError(
            "Yakimov ingestion produced empty canonical or ROI output. "
            "No output directory was published."
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(
        prefix=f".{destination.name}.tmp-",
        dir=destination.parent,
    ))

    try:
        canonical.to_csv(staging / "canonical.csv", index=False)
        roi_annotations.to_csv(staging / "roi_annotations.csv", index=False)

        if destination.is_symlink() or destination.exists():
            raise FileExistsError(
                f"Yakimov output directory appeared during ingestion: {destination}"
            )

        staging.rename(destination)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    return canonical, roi_annotations
