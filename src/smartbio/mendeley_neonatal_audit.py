"""Descriptive, non-quantitative audit of the Mendeley Neonatal Jaundice dataset.

Dataset: "Neonatal Jaundice Assessment: A Dataset of Forehead and Sternum Images
for Bilirubin Estimation", Mendeley Data, DOI 10.17632/yfsz6c36vc.1, CC BY 4.0.
Download it with scripts/mendeley_neonatal_download.py, which keeps the API record
in <root>/_source/.

The audit reads the local files and the published API record, and reports
aggregate counts only (no per-image or per-infant rows). It checks every file
against the published SHA-256, then puts the observed data through the existing
strict quantitative gate (assess_quantitative_eligibility) without relaxing it.
Fields the source does not provide stay missing: nothing is inferred from file
names, folder order or the dataset description. It trains and evaluates nothing.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import re
from pathlib import Path

import pandas as pd
from PIL import Image, UnidentifiedImageError

from .acquisition import REQUIRED_QUANTITATIVE_FIELDS
from .quality import QualityGateConfig, assess_image
from .readiness import REQUIRED_QUANTITATIVE_IDENTITY, assess_quantitative_eligibility
from .roi import TARGET_ROIS
from .target_provenance import REQUIRED_TARGET_PROVENANCE_FIELDS

DOI = "10.17632/yfsz6c36vc.1"
EXPECTED_LICENCE = "CC BY 4.0"
SOURCE_DIR = "_source"
SOURCE_DATASET = "Mendeley_NeonatalJaundice"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
TABULAR_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json", ".txt", ".tsv", ".ods", ".mat", ".docx", ".pdf"}
ROI_GEOMETRY_FIELDS = ("roi_x0", "roi_y0", "roi_x1", "roi_y1")
QUALITY_METRICS = ("sharpness", "dynamic_range", "saturation_ratio", "illum_cv", "mean_intensity")

VERDICT_PASS = "PASS"
VERDICT_FAIL = "FAIL"
VERDICT_DEVELOPMENT_ONLY = "DEVELOPMENT_ONLY"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _generic(message: str) -> str:
    message = re.sub(r"^row \d+: ", "", message)
    return re.sub(r"\d+", "N", message)


def load_source_record(root) -> tuple[dict, dict[str, str]]:
    """Return the published API record and its folder-id -> folder-name map."""
    source = Path(root) / SOURCE_DIR
    record = json.loads((source / "dataset.json").read_text(encoding="utf-8"))
    folders = json.loads((source / "folders.json").read_text(encoding="utf-8"))
    return record, {entry["id"]: entry["name"] for entry in folders}


def _declared_claims(description: str) -> dict[str, object]:
    """Claims stated in the source description, quoted as claims, not verified."""
    def find(pattern):
        match = re.search(pattern, description, flags=re.IGNORECASE)
        return match.group(1) if match else None

    infants = find(r"images of (\d+) infants")
    return {
        "declared_infants": int(infants) if infants else None,
        "declared_resolution": find(r"\((\d+\s*x\s*\d+) pixels\)"),
        "declared_capture_device": find(r"captured using (a [^.,]+?) connected"),
        "declares_tsb_from_blood": bool(re.search(r"TSB levels were determined via blood", description)),
        "declared_tcb_device": find(r"measured using the ([A-Z0-9]+ bilirubin meter)"),
        "declared_image_to_reference_delay": find(r"taken (within \d+ minutes) of TSB"),
        "declared_ethics_reference": find(r"\((IR\.[A-Z0-9.]+)\)"),
    }


def _source_summary(record: dict) -> dict[str, object]:
    licence = record.get("data_licence") or {}
    return {
        "doi": (record.get("doi") or {}).get("id"),
        "title": record.get("name"),
        "version": record.get("version"),
        "publish_date": record.get("publish_date"),
        "licence": licence.get("short_name"),
        "licence_url": licence.get("url"),
        "licence_is_cc_by_4": licence.get("short_name") == EXPECTED_LICENCE,
        "authors": [f"{c.get('first_name', '')} {c.get('last_name', '')}".strip()
                    for c in record.get("contributors", [])],
        "institutions": sorted({i.get("name") for i in record.get("institutions", [])}),
        "linked_articles": len(record.get("articles") or []),
        "declared_claims_unverified": _declared_claims(record.get("description") or ""),
    }


def _observed_frame(images: list[tuple[str, Path]], dims: dict[Path, tuple[int, int]]):
    """Only what is observed: no patient, target, reference or acquisition field."""
    rows = []
    for folder, path in images:
        width, height = dims.get(path, (None, None))
        rows.append({
            "image_id": f"{folder}/{path.name}",
            "image_path": str(path),
            "source_dataset": SOURCE_DATASET,
            "biomarker": "bilirubin",
            "roi_type": folder.strip().lower(),
            "image_width": width,
            "image_height": height,
        })
    return pd.DataFrame(rows)


def _contract_table(frame: pd.DataFrame) -> dict[str, dict[str, bool]]:
    def provided(column):
        return bool(column in frame.columns and frame[column].notna().all())

    groups = {
        "identity": sorted(REQUIRED_QUANTITATIVE_IDENTITY),
        "target": ["target_value", *sorted(REQUIRED_TARGET_PROVENANCE_FIELDS - {"biomarker"})],
        "roi": ["roi_type", *ROI_GEOMETRY_FIELDS, "image_width", "image_height"],
        "acquisition": sorted(REQUIRED_QUANTITATIVE_FIELDS),
    }
    return {group: {column: provided(column) for column in columns}
            for group, columns in groups.items()}


def audit_mendeley_neonatal(root, *, quality_config: QualityGateConfig | None = None) -> dict:
    root = Path(root)
    record, folder_names = load_source_record(root)
    entries = record.get("files") or []

    expected: dict[tuple[str, str], str] = {}
    unknown_folder = 0
    for entry in entries:
        folder = folder_names.get(entry.get("folder_id"))
        if folder is None:
            unknown_folder += 1
            continue
        expected[(folder, entry["filename"])] = entry["content_details"]["sha256_hash"]

    extensions = Counter(Path(name).suffix.lower() for _, name in expected)
    record_tabular = sorted(name for _, name in expected
                            if Path(name).suffix.lower() in TABULAR_EXTENSIONS)
    local_files = {(p.parent.name, p.name): p for p in root.glob("*/*")
                   if p.is_file() and p.parent.name != SOURCE_DIR}
    local_tabular = sorted(name for _, name in local_files
                           if Path(name).suffix.lower() in TABULAR_EXTENSIONS)

    missing = sorted(set(expected) - set(local_files))
    extra = sorted(set(local_files) - set(expected))
    hashes: dict[tuple[str, str], str] = {}
    mismatched = 0
    for key in sorted(set(expected) & set(local_files)):
        hashes[key] = _sha256(local_files[key])
        mismatched += hashes[key] != expected[key]

    images = [(folder, local_files[(folder, name)]) for folder, name in sorted(hashes)
              if Path(name).suffix.lower() in IMAGE_EXTENSIONS]
    formats, sizes, modes = Counter(), Counter(), Counter()
    exif_files, unreadable = 0, 0
    dims: dict[Path, tuple[int, int]] = {}
    for _, path in images:
        try:
            with Image.open(path) as image:
                image.load()
                formats[image.format] += 1
                sizes[f"{image.width}x{image.height}"] += 1
                modes[image.mode] += 1
                exif_files += bool(len(image.getexif()))
                dims[path] = (image.width, image.height)
        except (UnidentifiedImageError, OSError):
            unreadable += 1

    per_folder = Counter(folder for folder, _ in images)
    numbering = {}
    for folder in sorted(per_folder):
        stems = [p.stem for f, p in images if f == folder]
        numeric = sorted(int(s) for s in stems if s.isdigit())
        numbering[folder] = {
            "files": len(stems),
            "numeric_names": len(numeric),
            "min": numeric[0] if numeric else None,
            "max": numeric[-1] if numeric else None,
            "contiguous": bool(numeric) and numeric == list(range(numeric[0], numeric[-1] + 1)),
        }
    stem_sets = [{p.stem for f, p in images if f == folder} for folder in sorted(per_folder)]
    same_names = len(stem_sets) > 1 and all(s == stem_sets[0] for s in stem_sets)

    by_hash: dict[str, list[str]] = {}
    for (folder, _name), digest in hashes.items():
        by_hash.setdefault(digest, []).append(folder)
    duplicate_groups = [folders for folders in by_hash.values() if len(folders) > 1]

    config = quality_config or QualityGateConfig()
    quality = {}
    for folder in sorted(per_folder):
        statuses, flags = Counter(), Counter()
        values: dict[str, list[float]] = {name: [] for name in QUALITY_METRICS}
        for f, path in images:
            if f != folder or path not in dims:
                continue
            metrics = assess_image(path, config)
            statuses[metrics["quality_status"]] += 1
            for key, value in metrics.items():
                if key.startswith("flag_") and key != "flag_count" and value:
                    flags[key] += 1
            for name in QUALITY_METRICS:
                values[name].append(float(metrics[name]))
        quality[folder] = {
            "status_counts": dict(statuses),
            "flag_counts": dict(flags),
            "metric_medians": {name: round(float(pd.Series(v).median()), 4)
                               for name, v in values.items() if v},
        }

    frame = _observed_frame(images, dims)
    gate = assess_quantitative_eligibility(frame) if not frame.empty else {
        "valid": False, "status": "FAIL", "errors": ["No readable image."]}
    contract = _contract_table(frame)

    source = _source_summary(record)
    roi_allowed = sorted(TARGET_ROIS.get("bilirubin", set()))
    integrity_errors = []
    if not source["licence_is_cc_by_4"]:
        integrity_errors.append(f"licence is {source['licence']!r}, expected {EXPECTED_LICENCE!r}")
    if unknown_folder:
        integrity_errors.append(f"{unknown_folder} record file(s) in an unknown folder")
    if missing:
        integrity_errors.append(f"{len(missing)} published file(s) missing locally")
    if mismatched:
        integrity_errors.append(f"{mismatched} file(s) differ from the published SHA-256")
    if unreadable:
        integrity_errors.append(f"{unreadable} unreadable image(s)")

    if integrity_errors:
        verdict = VERDICT_FAIL
    elif gate["valid"]:
        verdict = VERDICT_PASS
    else:
        verdict = VERDICT_DEVELOPMENT_ONLY

    fingerprint = hashlib.sha256("\n".join(
        f"{folder}/{name}:{digest}" for (folder, name), digest in sorted(hashes.items())
    ).encode("utf-8")).hexdigest()

    return {
        "source": source,
        "files": {
            "in_published_record": len(entries),
            "record_extensions": dict(extensions),
            "record_tabular_or_document_files": record_tabular,
            "local_tabular_or_document_files": local_tabular,
            "per_folder": dict(per_folder),
            "missing_locally": len(missing),
            "extra_local_files": len(extra),
            "sha256_verified": len(hashes) - mismatched,
            "sha256_mismatched": mismatched,
            "content_fingerprint_sha256": fingerprint,
        },
        "images": {
            "readable": len(dims),
            "unreadable": unreadable,
            "formats": dict(formats),
            "dimensions": dict(sizes),
            "colour_modes": dict(modes),
            "files_with_exif": exif_files,
        },
        "identity": {
            "numbering_per_folder": numbering,
            "same_file_names_in_every_folder": bool(same_names),
            "patient_identifier_published": False,
            "cross_folder_pairing_documented": False,
            "declared_infants": source["declared_claims_unverified"]["declared_infants"],
            "max_images_per_folder": max(per_folder.values()) if per_folder else 0,
        },
        "duplicates": {
            "exact_duplicate_groups": len(duplicate_groups),
            "exact_duplicate_groups_within_one_folder": sum(len(set(g)) == 1 for g in duplicate_groups),
            "exact_duplicate_groups_across_folders": sum(len(set(g)) > 1 for g in duplicate_groups),
        },
        "targets": {
            "tsb_values_published": False,
            "tcb_values_published": False,
            "basis": "the published record and the local copy contain no tabular or document file",
        } if not (record_tabular or local_tabular) else {
            "tsb_values_published": None,
            "tcb_values_published": None,
            "basis": "tabular/document files present: inspect them before any conclusion",
        },
        "roi": {
            "folder_sites": sorted(per_folder),
            "bilirubin_sites_allowed_by_contract": roi_allowed,
            "folder_sites_allowed_by_contract": sorted(
                s for s in (f.strip().lower() for f in per_folder) if s in roi_allowed),
            "roi_geometry_published": False,
        },
        "quality_gate": {
            "config": "QualityGateConfig defaults (njn_v1 values, engineering choices, W6); unchanged",
            "thresholds": {
                "low_sharpness": config.low_sharpness,
                "high_illum_cv": config.high_illum_cv,
                "high_saturation": config.high_saturation,
                "low_dynamic_range": config.low_dynamic_range,
            },
            "per_folder": quality,
            "note": "descriptive only; thresholds were not fitted on microscope images",
        },
        "strict_contract": {
            "fields_provided": contract,
            "quantitative_gate_status": gate["status"],
            "quantitative_gate_error_types": dict(
                Counter(_generic(e) for e in gate["errors"]).most_common(20)),
        },
        "integrity_errors": integrity_errors,
        "verdict": verdict,
        "verdict_rule": (
            "FAIL if licence, file presence, SHA-256 or readability fails; "
            "PASS only if the unchanged strict quantitative gate passes; "
            "otherwise DEVELOPMENT_ONLY"
        ),
        "model_training_or_evaluation": "none",
    }
