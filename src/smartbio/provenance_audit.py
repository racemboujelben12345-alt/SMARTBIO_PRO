"""Partition-level provenance and leakage auditing.

The audit is deliberately fail-closed: development/evaluation partitions are
checked for patient, acquisition, and sample identity overlap before results
are considered valid.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping
import pandas as pd


@dataclass(frozen=True)
class PartitionAudit:
    partitions: tuple[str, ...]
    patient_overlaps: dict[str, tuple[str, ...]]
    acquisition_overlaps: dict[str, tuple[str, ...]]
    sample_overlaps: dict[str, tuple[str, ...]]

    @property
    def passed(self) -> bool:
        return not (
            self.patient_overlaps
            or self.acquisition_overlaps
            or self.sample_overlaps
        )


def audit_partitions(
    partitions: Mapping[str, pd.DataFrame],
    *,
    patient_col: str = "patient_id",
    acquisition_col: str = "acquisition_id",
    sample_col: str = "sample_id",
) -> PartitionAudit:
    if len(partitions) < 2:
        raise ValueError("at least two partitions are required.")

    names = tuple(partitions.keys())
    sets: dict[str, dict[str, set]] = {}
    for name, frame in partitions.items():
        if frame.empty:
            raise ValueError(f"partition '{name}' is empty.")
        missing = {patient_col, acquisition_col, sample_col} - set(frame.columns)
        if missing:
            raise ValueError(f"partition '{name}' missing: {sorted(missing)}")
        sets[name] = {
            "patient": set(frame[patient_col].dropna()),
            "acquisition": set(frame[acquisition_col].dropna()),
            "sample": set(frame[sample_col].dropna()),
        }

    patient_overlaps: dict[str, tuple[str, ...]] = {}
    acquisition_overlaps: dict[str, tuple[str, ...]] = {}
    sample_overlaps: dict[str, tuple[str, ...]] = {}

    for i, left in enumerate(names):
        for right in names[i + 1:]:
            key = f"{left}__vs__{right}"
            po = sets[left]["patient"] & sets[right]["patient"]
            ao = sets[left]["acquisition"] & sets[right]["acquisition"]
            so = sets[left]["sample"] & sets[right]["sample"]
            if po:
                patient_overlaps[key] = tuple(sorted(map(str, po)))
            if ao:
                acquisition_overlaps[key] = tuple(sorted(map(str, ao)))
            if so:
                sample_overlaps[key] = tuple(sorted(map(str, so)))

    return PartitionAudit(
        partitions=names,
        patient_overlaps=patient_overlaps,
        acquisition_overlaps=acquisition_overlaps,
        sample_overlaps=sample_overlaps,
    )


def _file_sha256(path) -> str:
    import hashlib
    from pathlib import Path

    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_partition_image_content(
    partitions: Mapping[str, pd.DataFrame],
    *,
    image_col: str = "image_path",
    patient_col: str = "patient_id",
    sample_col: str = "image_id",
) -> dict[str, object]:
    """Hash every image file and refuse byte-identical content across boundaries.

    Identity columns can differ while the pixels are the same: an image copied
    under another patient or image ID would leak between partitions without any
    ID overlap. This check fails closed when:

    - an image file is missing or cannot be read;
    - the same content appears in more than one partition;
    - the same content belongs to more than one patient within a partition
      (the cross-patient conflict an exclusion manifest must resolve upstream);
    - the same content is repeated for one patient (a pseudo-replicate that
      would count twice in training and in the patient's mean prediction;
      ``split`` resolves it upstream).

    Errors carry counts only, never patient identifiers or hashes. Returns an
    aggregate summary, including one SHA-256 over the sorted (sample ID,
    content hash) pairs that identifies the exact image content an experiment
    used.
    """
    import hashlib

    errors: list[str] = []
    records = []
    for name, frame in partitions.items():
        missing = {image_col, patient_col, sample_col} - set(frame.columns)
        if missing:
            errors.append(f"{name}: missing columns for image content check: {sorted(missing)}")
            continue
        unreadable = 0
        for path, patient, sample in zip(frame[image_col], frame[patient_col], frame[sample_col]):
            text = None if pd.isna(path) else str(path).strip()
            try:
                if not text:
                    raise OSError("empty image path")
                content = _file_sha256(text)
            except OSError:
                unreadable += 1
                continue
            records.append((name, str(patient).strip(), str(sample).strip(), content))
        if unreadable:
            errors.append(f"{name}: {unreadable} image file(s) are missing or unreadable.")

    table = pd.DataFrame(records, columns=["partition", "patient", "sample", "sha256"])
    by_content = table.groupby("sha256")
    cross_partition = int((by_content["partition"].nunique() > 1).sum())
    if cross_partition:
        errors.append(
            f"{cross_partition} identical image content(s) appear in more than one "
            "partition; partitions are not content-disjoint."
        )
    within = table.groupby(["partition", "sha256"])["patient"].nunique()
    cross_patient = int((within > 1).sum())
    if cross_patient:
        errors.append(
            f"{cross_patient} identical image content(s) are assigned to more than one "
            "patient inside a partition; resolve them with an exclusion manifest first."
        )
    repeats = table.groupby(["partition", "patient", "sha256"]).size()
    within_patient = int((repeats > 1).sum())
    if within_patient:
        errors.append(
            f"{within_patient} image content(s) are repeated within one patient; "
            "deduplicate them upstream (split --within-patient-duplicates)."
        )
    if errors:
        raise ValueError("Image content check failed: " + "; ".join(errors))

    pairs = "\n".join(sorted(f"{s}\t{h}" for s, h in zip(table["sample"], table["sha256"])))
    return {
        "status": "PASS",
        "images_hashed": int(len(table)),
        "unique_contents": int(table["sha256"].nunique()),
        "within_patient_repeated_contents": 0,
        "cross_partition_contents": 0,
        "cross_patient_contents": 0,
        "image_content_manifest_sha256": hashlib.sha256(pairs.encode("utf-8")).hexdigest(),
    }
