import argparse
import json
from pathlib import Path
import pandas as pd
import yaml

from .schema import IDENTITY_COLUMNS, ColumnMapping, read_canonical_csv
from .data_origin import summarize_data_origin
from .schema_discovery import print_schema_report
from .canonical import build_canonical
from .audit import (
    inventory, exact_duplicate_groups, cross_patient_duplicate_groups, quality_audit,
    missingness, target_summary, audit_gate
)
from .splits import (
    patient_split,
    assert_no_patient_overlap,
    content_aware_split,
)
from .features import extract_dataset
from .validator import validate_canonical
from .readiness import assess_quantitative_eligibility
from .acquisition import REQUIRED_QUANTITATIVE_FIELDS
from .biophysics import validate_physical_capture
from .quality import QualityGateConfig, assess_paths
from .ingestion import ingest_sewa_local, ingest_yakimov_local, load_metadata_table
from .sewa_preflight import preflight_sewa
from .fingertip_preflight import preflight_fingertip
from .fingertip_video_validation import validate_fingertip_videos
from .experimental_intake import audit_experimental_intake
from .optical_pipeline import OpticalPreprocessConfig, preprocess_roi
from .roi import (
    crop as crop_roi,
    roi_box_from_values,
    validate_roi_geometry,
    validate_roi_type,
)
from .scientific_experiment import ScientificExperimentConfig, run_frozen_scientific_experiment
from .frozen_protocol import validate_frozen_benchmark_record
from .exclusions import (
    apply_within_patient_policy,
    draft_manifest,
    prepare_rows,
    within_patient_duplicate_patients,
)
from .output_policy import OutputPathError, validate_output_paths

# Manifest CSVs: keep identity columns as exact strings (leading zeros).
IDENTITY_CSV_DTYPE = {column: "string" for column in IDENTITY_COLUMNS}
OUTPUT_HELP = "New output file/directory; inside a Git repository it must be git-ignored, and existing targets are never overwritten (recommended local root: outputs/local/)."


def _guard_output_paths(command: str, *paths) -> None:
    """Refuse unsafe or pre-existing outputs before a CLI command writes data."""
    try:
        validate_output_paths(
            [path for path in paths if path is not None],
            command=command,
        )
    except OutputPathError as exc:
        raise SystemExit(str(exc)) from exc


_IDENTITY_CSV_COLUMNS = (
    "patient_id",
    "image_id",
    "acquisition_id",
    "reference_measurement_id",
)


def _read_csv_with_string_identities(
    path,
    *,
    identity_columns: tuple[str, ...] = _IDENTITY_CSV_COLUMNS,
) -> pd.DataFrame:
    """Read CSV metadata while preserving exact textual identifiers."""
    dtype = {col: "string" for col in identity_columns if col}
    return pd.read_csv(path, dtype=dtype)

def mapping_from_yaml(path):
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    c = cfg["columns"]
    required = ["patient_id","image_path","target_value"]
    if any(not c.get(k) or str(c[k]).startswith("YOUR_") for k in required):
        raise ValueError("Explicit mapping is incomplete.")
    return ColumnMapping(**c)

def main():
    parser = argparse.ArgumentParser(prog="smartbio")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("discover")
    p.add_argument("--metadata", required=True)

    p = sub.add_parser("canonicalize")
    p.add_argument("--metadata", required=True)
    p.add_argument("--mapping", required=True)
    p.add_argument("--dataset", required=True)
    p.add_argument("--biomarker", required=True, choices=["hemoglobin","bilirubin"])
    p.add_argument("--unit", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("audit")
    p.add_argument("--metadata", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)
    p.add_argument("--exclusions", default=None,
                   help="Local exclusion manifest (SHA-256 based); validated against the files.")

    p = sub.add_parser("split")
    p.add_argument("--metadata", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)
    p.add_argument("--exclusions", default=None,
                   help="Local exclusion manifest (SHA-256 based); validated against the files.")
    p.add_argument(
        "--within-patient-duplicates", default="deduplicate",
        choices=["deduplicate", "exclude-patients"],
        help=(
            "Content repeated inside one patient. 'deduplicate' (primary analysis) keeps "
            "one copy. 'exclude-patients' (sensitivity analysis) splits exactly as "
            "'deduplicate', then removes every affected patient from its partition, so "
            "all other patients keep the same partition."
        ),
    )

    p = sub.add_parser(
        "content-split",
        help="Create a patient- and exact-image-content-disjoint split.",
    )
    p.add_argument("--metadata", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)
    p.add_argument("--seed", type=int, default=42)

    p = sub.add_parser("features")
    p.add_argument("--metadata", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)
    p.add_argument("--quality-gated", action="store_true",
                   help="Route ROIs through the optical quality gate before feature extraction.")
    p.add_argument("--exclusions", default=None,
                   help="Local exclusion manifest (SHA-256 based); validated against the files.")

    p = sub.add_parser("exclusions-draft")
    p.add_argument("--metadata", required=True)
    p.add_argument(
        "--output",
        required=True,
        help=(
            "Local manifest path; must be git-ignored if inside the repository. "
            "Use a new path; existing outputs are never overwritten."
        ),
    )

    p = sub.add_parser("neojaundice-audit")
    p.add_argument("--csv", required=True)
    p.add_argument("--images", required=True)
    p.add_argument(
        "--output",
        required=True,
        help=(
            "Aggregate JSON report (no patient rows). Use a new path; if inside "
            "the repository it must be git-ignored (recommended: outputs/local/)."
        ),
    )
    p.add_argument(
        "--canonical-output",
        default=None,
        help=(
            "Optional local canonical CSV. Use a new path; if inside the repository "
            "it must be git-ignored."
        ),
    )

    p = sub.add_parser(
        "mendeley-neonatal-audit",
        help="Aggregate audit of the Mendeley Neonatal Jaundice dataset (no training).",
    )
    p.add_argument(
        "--root",
        required=True,
        help="Folder written by scripts/mendeley_neonatal_download.py (with _source/).",
    )
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("physics-audit")
    p.add_argument("--metadata", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("sewa-preflight")
    p.add_argument("--metadata", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("fingertip-preflight")
    p.add_argument("--manifest", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("fingertip-video-validate")
    p.add_argument("--manifest", required=True)
    p.add_argument("--video-root", default=None)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("ingest-sewa")
    p.add_argument("--metadata", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)
    p.add_argument(
        "--target-kind",
        choices=("auto", "cbc", "venous", "survey"),
        default="auto",
        help="Hb target view to ingest; auto refuses exports containing both CBC and venous Hb.",
    )

    p = sub.add_parser(
        "ingest-yakimov",
        help="Ingest local Yakimov Hb metadata and separate ROI annotations.",
    )
    p.add_argument("--metadata", required=True)
    p.add_argument("--images", required=True)
    p.add_argument("--output-dir", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("experimental-intake")
    p.add_argument("--manifest", required=True)
    p.add_argument("--data-root", default=None)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)
    p.add_argument("--biomarker", required=True, choices=["hemoglobin","bilirubin"])
    p.add_argument("--unit", required=True)

    p = sub.add_parser("optical-audit")
    p.add_argument("--metadata", required=True)
    p.add_argument("--data-root", default=None)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)
    p.add_argument("--min-valid-fraction", type=float, default=0.80)

    p = sub.add_parser("scientific-experiment")
    p.add_argument("--freeze-record", required=True,
                   help="Freeze record JSON; the experiment runs only after a passing freeze audit.")
    p.add_argument("--canonical", required=True,
                   help="Canonical table whose SHA-256 is pinned in the freeze record.")
    p.add_argument("--train", required=True)
    p.add_argument("--calibration", required=True)
    p.add_argument("--test", required=True)
    p.add_argument("--dataset", required=True)
    p.add_argument("--dataset-version", required=True)
    p.add_argument("--split-protocol", required=True)
    p.add_argument("--biomarker", required=True, choices=["hemoglobin","bilirubin"])
    p.add_argument("--unit", required=True)
    p.add_argument("--features", required=True, help="Comma-separated feature column names")
    baseline = p.add_mutually_exclusive_group()
    baseline.add_argument("--covariates", default=None,
                          help="Comma-separated covariate-only baseline columns; must equal the "
                               "freeze record's covariate_baseline.covariate_columns.")
    baseline.add_argument("--intercept-only-baseline", action="store_true",
                          help="Declare the intercept-only baseline (freeze record: covariate_columns []).")
    p.add_argument("--model", default="ridge", choices=["linear","ridge","lasso","random_forest","gradient_boosting"])
    p.add_argument("--calibration-id", default="none")
    p.add_argument("--alpha", type=float, default=0.10)
    p.add_argument("--max-interval-width", type=float, default=None)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--bootstrap", type=int, default=2000)
    p.add_argument("--permutations", type=int, default=2000)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("quality")
    p.add_argument("--images", required=True)
    p.add_argument("--config", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    p = sub.add_parser("freeze-audit")
    p.add_argument("--record", required=True)
    p.add_argument("--canonical", required=True)
    p.add_argument("--train", required=True)
    p.add_argument("--calibration", required=True)
    p.add_argument("--test", required=True)
    p.add_argument("--output", required=True, help=OUTPUT_HELP)

    args = parser.parse_args()

    if args.cmd == "discover":
        print_schema_report(_read_csv_with_string_identities(args.metadata))

    elif args.cmd == "canonicalize":
        _guard_output_paths("CANONICALIZE", args.output)
        mapping = mapping_from_yaml(args.mapping)
        identity_cols = tuple(
            col
            for col in (
                mapping.patient_id,
                mapping.image_id,
                mapping.acquisition_id,
                mapping.reference_measurement_id,
            )
            if col
        )
        raw = _read_csv_with_string_identities(
            args.metadata, identity_columns=identity_cols
        )
        result = build_canonical(
            raw, mapping, args.dataset, args.biomarker, args.unit
        )
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        result.to_csv(args.output, index=False)

    elif args.cmd == "audit":
        _guard_output_paths("AUDIT", args.output)
        out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
        df = read_canonical_csv(args.metadata)
        validation = validate_canonical(df)
        if not validation["valid"]:
            (out / "schema_validation.json").write_text(
                json.dumps(validation, indent=2), encoding="utf-8"
            )
            raise SystemExit("SCHEMA VALIDATION FAILED: " + "; ".join(validation["errors"]))
        exclusion_summary = {"manifest": "none"}
        if args.exclusions:
            try:
                df, _, exclusion_summary = prepare_rows(
                    df, args.exclusions, require_readable=False, require_no_conflicts=False,
                    within_patient_duplicates="keep",
                )
            except ValueError as exc:
                raise SystemExit(f"AUDIT FAILED: {exc}") from exc
        inv = inventory(df)
        dups = exact_duplicate_groups(inv)
        qual = quality_audit(inv)

        inv.to_csv(out/"inventory.csv", index=False)
        dups.to_csv(out/"exact_duplicates.csv", index=False)
        qual.to_csv(out/"quality.csv", index=False)
        missingness(df).to_csv(out/"missingness.csv", index=False)
        target_summary(df).to_csv(out/"target_summary.csv", index=False)

        split_report = None
        split_error = None
        try:
            split_parts = []
            for _, part in df.groupby("biomarker"):
                tr, va, te = patient_split(part)
                assert_no_patient_overlap(tr, va, te)
                split_parts.extend([tr, va, te])
            split_report = {"passed": True, "note": "patient-level split verified per biomarker"}
        except Exception as exc:
            split_error = str(exc)
            split_report = {"passed": False, "error": split_error}

        checks, integrity_passed = audit_gate(
            inv, qual, dups, split_report=split_report
        )
        quantitative = assess_quantitative_eligibility(df)
        benchmark_eligible = bool(integrity_passed and quantitative["valid"])
        report = {
            # Label derived from the audited rows; it changes no check or gate.
            **summarize_data_origin(df),
            "records": int(len(df)),
            "patients": int(df["patient_id"].nunique()),
            "biomarkers": sorted(df["biomarker"].dropna().unique().tolist()),
            "checks": checks,
            "cross_patient_duplicate_groups": int(len(cross_patient_duplicate_groups(inv))),
            "within_patient_duplicate_patients": int(len(within_patient_duplicate_patients(inv))),
            "exclusions": exclusion_summary,
            "data_integrity_passed": bool(integrity_passed),
            "quantitative_eligibility": quantitative,
            "quantitative_eligibility_passed": bool(quantitative["valid"]),
            "benchmark_eligible": benchmark_eligible,
            "benchmark_status": "NOT_RUN",
            "benchmark_note": (
                "Eligibility only. No model benchmark or performance evaluation "
                "was executed by the audit command."
            ),
        }
        (out/"FINAL_DATA_AUDIT.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )
        print(json.dumps(report, indent=2))
        if not integrity_passed:
            raise SystemExit(
                "AUDIT FAILED: data integrity checks did not pass."
            )
        if not quantitative["valid"]:
            raise SystemExit(
                "AUDIT FAILED: quantitative eligibility is not established; "
                "benchmark execution remains closed."
            )

    elif args.cmd == "split":
        df = read_canonical_csv(args.metadata)
        # Content-level leakage guard: identical images assigned to different
        # patients cannot be kept apart by a patient-level split unless every
        # copy is excluded through a validated manifest.
        try:
            df, inv, exclusion_summary = prepare_rows(
                df, args.exclusions, within_patient_duplicates="keep"
            )
        except ValueError as exc:
            raise SystemExit(f"SPLIT REFUSED: {exc}") from exc
        # The primary analysis always splits the deduplicated rows. The
        # sensitivity analysis removes affected patients only after splitting,
        # so every other patient keeps its primary-analysis partition.
        affected_patients = within_patient_duplicate_patients(inv)
        policy = args.within_patient_duplicates.replace("-", "_")
        df, inv, within = apply_within_patient_policy(df, inv, "deduplicate")
        rows_written = int(len(df))
        if policy == "exclude_patients":
            affected_rows = int(
                df["patient_id"].astype("string").str.strip().isin(affected_patients).sum()
            )
            rows_written -= affected_rows
            within = {
                **within,
                "within_patient_duplicate_policy": policy,
                "within_patient_rows_removed": within["within_patient_rows_removed"] + affected_rows,
                "within_patient_patients_removed": len(affected_patients),
            }
        exclusion_summary.update(within)
        exclusion_summary["rows_kept"] = rows_written
        print(json.dumps({"exclusions": exclusion_summary}, indent=2))
        output_paths = [
            Path(f"{args.output}_{biomarker}_{partition}.csv")
            for biomarker in sorted(df["biomarker"].dropna().astype(str).unique())
            for partition in ("train", "validation", "test")
        ]
        _guard_output_paths("SPLIT", *output_paths)
        base = Path(args.output)
        base.parent.mkdir(parents=True, exist_ok=True)
        for biomarker, part in df.groupby("biomarker"):
            tr, va, te = patient_split(part)
            if policy == "exclude_patients":
                tr, va, te = (
                    frame[~frame["patient_id"].astype("string").str.strip().isin(affected_patients)]
                    for frame in (tr, va, te)
                )
                if tr.empty or va.empty or te.empty:
                    raise SystemExit("SPLIT REFUSED: excluding affected patients emptied a partition.")
            assert_no_patient_overlap(tr, va, te)
            tr.to_csv(f"{args.output}_{biomarker}_train.csv", index=False)
            va.to_csv(f"{args.output}_{biomarker}_validation.csv", index=False)
            te.to_csv(f"{args.output}_{biomarker}_test.csv", index=False)

    elif args.cmd == "content-split":
        output_paths = [
            Path(f"{args.output}_{partition}.csv")
            for partition in ("train", "validation", "test")
        ]
        manifest_path = Path(f"{args.output}_manifest.json")

        # Protect every target before reading images or writing outputs.
        _guard_output_paths(
            "CONTENT-AWARE SPLIT",
            *output_paths,
            manifest_path,
        )

        df = read_canonical_csv(args.metadata)
        inv = inventory(df)

        if inv.empty:
            raise SystemExit("CONTENT-AWARE SPLIT REFUSED: metadata is empty.")

        missing = int((~inv["exists"].fillna(False)).sum())
        unreadable = int((~inv["readable"].fillna(False)).sum())

        if missing or unreadable:
            raise SystemExit(
                "CONTENT-AWARE SPLIT REFUSED: "
                f"{missing} missing images and {unreadable} unreadable images."
            )

        try:
            train, val, test = content_aware_split(
                inv,
                seed=args.seed,
            )
        except (ValueError, AssertionError) as exc:
            raise SystemExit(
                f"CONTENT-AWARE SPLIT REFUSED: {exc}"
            ) from exc

        partitions = {
            "train": train,
            "validation": val,
            "test": test,
        }

        # Export canonical columns only. SHA-256 and inventory details
        # remain internal to the split and are not written to CSV files.
        canonical_columns = list(df.columns)

        # Create the destination only after all input and split checks pass.
        base = Path(args.output)
        base.parent.mkdir(parents=True, exist_ok=True)

        for name, part in partitions.items():
            part.loc[:, canonical_columns].to_csv(
                Path(f"{args.output}_{name}.csv"),
                index=False,
            )

        summary = {
            "method": "connected_patient_and_exact_sha256_components",
            "seed": int(args.seed),
            "requested_fractions": {
                "train": 0.70,
                "validation": 0.15,
                "test": 0.15,
            },
            "total_images": int(len(inv)),
            "total_patients": int(inv["patient_id"].nunique()),
            "unique_image_hashes": int(inv["sha256"].nunique()),
            "partitions": {
                name: {
                    "images": int(len(part)),
                    "patients": int(part["patient_id"].nunique()),
                }
                for name, part in partitions.items()
            },
            "patient_overlap": False,
            "exact_sha256_overlap": False,
            "all_input_rows_retained": True,
            "usage_class": "development_only",
            "quantitative_eligibility": "not_established",
            "clinical_validation_claimed": False,
            "privacy_note": (
                "Aggregate summary only; no patient IDs, image IDs, "
                "image paths, or SHA-256 values are included."
            ),
        }

        manifest_path.write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8",
        )
        print(json.dumps(summary, indent=2))

    elif args.cmd == "features":
        _guard_output_paths("FEATURES", args.output)
        df = read_canonical_csv(args.metadata)
        if args.exclusions and "patient_id" not in df.columns:
            raise SystemExit("FEATURES REFUSED: patient_id is required to apply an exclusion manifest.")
        if (args.exclusions or args.quality_gated) and "patient_id" in df.columns:
            try:
                df, _, exclusion_summary = prepare_rows(
                    df, args.exclusions, require_readable=False,
                    require_no_conflicts=args.quality_gated,
                )
            except ValueError as exc:
                raise SystemExit(f"FEATURES REFUSED: {exc}") from exc
            print(json.dumps({"exclusions": exclusion_summary}, indent=2))
        extract_dataset(df, args.output, quality_gated=args.quality_gated)

    elif args.cmd == "exclusions-draft":
        out = Path(args.output)
        try:
            _guard_output_paths("EXCLUSIONS DRAFT", out)
        except SystemExit as exc:
            message = str(exc)
            if "output already exists" in message:
                raise SystemExit(
                    "EXCLUSIONS DRAFT REFUSED: output exists; a reviewed manifest "
                    "is never overwritten."
                ) from exc
            if "not git-ignored" in message:
                raise SystemExit(
                    "EXCLUSIONS DRAFT REFUSED: the output path is tracked by git or "
                    "is not git-ignored; keep the real manifest local in a "
                    "git-ignored folder such as data/metadata/exclusions/."
                ) from exc
            raise
        draft = draft_manifest(read_canonical_csv(args.metadata))
        out.parent.mkdir(parents=True, exist_ok=True)
        draft.to_csv(out, index=False)
        print(json.dumps({
            "entries": int(len(draft)),
            "images_covered": int(draft["expected_copies"].sum()),
            "status": "under_investigation",
            "note": "Local file only. Review each entry; never commit it.",
        }, indent=2))

    elif args.cmd == "neojaundice-audit":
        _guard_output_paths(
            "NEOJAUNDICE AUDIT", args.output, args.canonical_output
        )
        from .neojaundice_audit import audit_neojaundice
        report = audit_neojaundice(args.csv, args.images, canonical_output=args.canonical_output)
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))

    elif args.cmd == "mendeley-neonatal-audit":
        _guard_output_paths("MENDELEY NEONATAL AUDIT", args.output)
        from .mendeley_neonatal_audit import audit_mendeley_neonatal
        report = audit_mendeley_neonatal(args.root)
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))

    elif args.cmd == "sewa-preflight":
        _guard_output_paths("SEWA PREFLIGHT", args.output)
        report = preflight_sewa(load_metadata_table(args.metadata))
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        print(json.dumps(report.to_dict(), indent=2))
        if not report.passed:
            raise SystemExit("SEWA PREFLIGHT NOT READY: downstream quantitative gates remain closed.")

    elif args.cmd == "fingertip-preflight":
        _guard_output_paths("FINGERTIP PREFLIGHT", args.output)
        report = preflight_fingertip(load_metadata_table(args.manifest, csv_dtype=IDENTITY_CSV_DTYPE))
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        print(json.dumps(report.to_dict(), indent=2))
        if not report.passed:
            raise SystemExit("FINGERTIP PREFLIGHT NOT READY: downstream quantitative gates remain closed.")

    elif args.cmd == "fingertip-video-validate":
        _guard_output_paths("FINGERTIP VIDEO VALIDATION", args.output)
        manifest = load_metadata_table(args.manifest, csv_dtype=IDENTITY_CSV_DTYPE)
        report = validate_fingertip_videos(manifest, video_root=args.video_root)
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=True)
        (out / "validation.json").write_text(
            json.dumps(report.to_dict(), indent=2), encoding="utf-8"
        )
        pd.DataFrame(
            [record.to_dict() for record in report.records]
        ).to_json(out / "records.json", orient="records", indent=2)
        print(json.dumps({
            "rows": report.rows,
            "patients": report.unique_patients,
            "files_found": report.files_found,
            "files_missing": report.files_missing,
            "readable_videos": report.readable_videos,
            "unreadable_videos": report.unreadable_videos,
            "duplicate_files": report.duplicate_files,
            "passed": report.passed,
        }, indent=2))
        if not report.passed:
            raise SystemExit(
                "FINGERTIP VIDEO VALIDATION FAILED: assets are not ready for downstream analysis."
            )

    elif args.cmd == "ingest-sewa":
        _guard_output_paths("SEWA INGESTION", args.output)
        result = ingest_sewa_local(
            args.metadata,
            output_path=args.output,
            target_kind=args.target_kind,
        )
        print(json.dumps({
            "records": int(len(result)),
            "patients": int(result["patient_id"].nunique()),
            "output": str(args.output),
            "target_kind": args.target_kind,
            "quantitative_ready": False,
            "status": "DEVELOPMENT_ONLY",
            "note": (
                "Ingestion only; acquisition/provenance gates still required. "
                "Survey targets are self-reported and are not laboratory references."
            ),
        }, indent=2))

    elif args.cmd == "ingest-yakimov":
        _guard_output_paths("YAKIMOV INGESTION", args.output_dir)
        canonical, roi_annotations = ingest_yakimov_local(
            args.metadata,
            images_dir=args.images,
            output_dir=args.output_dir,
        )
        print(json.dumps({
            "records": int(len(canonical)),
            "patients": int(canonical["patient_id"].nunique()),
            "roi_annotations": int(len(roi_annotations)),
            "output_dir": str(args.output_dir),
            "quantitative_ready": False,
            "status": "DEVELOPMENT_ONLY",
            "note": (
                "Ingestion only. Row-level reference measurement linkage and "
                "acquisition provenance remain incomplete; not approved for "
                "quantitative training, benchmarking, or clinical validation."
            ),
        }, indent=2))

    elif args.cmd == "experimental-intake":
        _guard_output_paths("EXPERIMENTAL INTAKE", args.output)
        manifest = load_metadata_table(args.manifest, csv_dtype=IDENTITY_CSV_DTYPE)
        report = audit_experimental_intake(
            manifest,
            data_root=args.data_root,
            require_assets=True,
            expected_biomarker=args.biomarker,
            expected_unit=args.unit,
        )
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({
            "passed": report["passed"],
            "rows": report["n_rows"],
            "patients": report["n_unique_patients"],
            "unique_assets": report["n_unique_assets"],
            "errors": len(report["errors"]),
        }, indent=2))
        if not report["passed"]:
            raise SystemExit("EXPERIMENTAL INTAKE FAILED: quantitative analysis remains closed.")

    elif args.cmd == "optical-audit":
        _guard_output_paths("OPTICAL AUDIT", args.output)
        df = read_canonical_csv(args.metadata)
        required = {"image_path", "biomarker", "roi_type", "roi_x0", "roi_y0", "roi_x1", "roi_y1"}
        missing = required - set(df.columns)
        if missing:
            raise SystemExit(f"OPTICAL AUDIT FAILED: missing columns {sorted(missing)}")

        data_root = Path(args.data_root) if args.data_root else None
        records = []
        for idx, row in df.iterrows():
            record = {
                "row": int(idx),
                "image_id": row.get("image_id"),
                "patient_id": row.get("patient_id"),
                "biomarker": row.get("biomarker"),
                "roi_type": row.get("roi_type"),
            }
            try:
                biomarker = str(row["biomarker"]).strip().lower()
                roi_type = str(row["roi_type"]).strip().lower()
                validate_roi_type(biomarker, roi_type)
                path = Path(str(row["image_path"]))
                if data_root is not None and not path.is_absolute():
                    path = data_root / path
                from .features import load_rgb
                image = load_rgb(path)
                height, width = image.shape[:2]
                box = roi_box_from_values(
                    row["roi_x0"], row["roi_y0"], row["roi_x1"], row["roi_y1"]
                )
                validate_roi_geometry(box, image_width=width, image_height=height)
                roi = crop_roi(image, box)
                result = preprocess_roi(
                    roi,
                    config=OpticalPreprocessConfig(
                        min_valid_fraction=args.min_valid_fraction
                    ),
                )
                record.update(result.summary())
                record["image_path"] = str(path)
                record["passed"] = result.quality_status == "PASS"
            except Exception as exc:
                record.update({
                    "quality_status": "ERROR",
                    "passed": False,
                    "error": str(exc),
                })
            records.append(record)

        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        result_df = pd.DataFrame(records)
        result_df.to_csv(out, index=False)
        summary = {
            "records": int(len(result_df)),
            "passed": int(result_df["passed"].sum()) if len(result_df) else 0,
            "failed": int((~result_df["passed"]).sum()) if len(result_df) else 0,
            "output": str(out),
            "raw_images_modified": False,
            "scientific_status": "engineering_optical_audit_only",
        }
        print(json.dumps(summary, indent=2))
        if summary["failed"]:
            raise SystemExit("OPTICAL AUDIT FAILED: quantitative optical preprocessing remains closed.")

    elif args.cmd == "scientific-experiment":
        _guard_output_paths("SCIENTIFIC EXPERIMENT", args.output)
        features = tuple(x.strip() for x in args.features.split(",") if x.strip())
        if not features:
            raise SystemExit("SCIENTIFIC EXPERIMENT FAILED: at least one feature is required.")
        if args.intercept_only_baseline:
            covariates = ()
        elif args.covariates is not None:
            covariates = tuple(x.strip() for x in args.covariates.split(",") if x.strip())
            if not covariates:
                raise SystemExit(
                    "SCIENTIFIC EXPERIMENT FAILED: --covariates is empty; "
                    "use --intercept-only-baseline for the intercept-only baseline."
                )
        else:
            covariates = None
        config = ScientificExperimentConfig(
            dataset=args.dataset,
            dataset_version=args.dataset_version,
            split_protocol=args.split_protocol,
            biomarker=args.biomarker,
            unit=args.unit,
            feature_columns=features,
            model=args.model,
            calibration_id=args.calibration_id,
            alpha=args.alpha,
            max_interval_width=args.max_interval_width,
            random_seed=args.seed,
            covariate_columns=covariates,
        )
        try:
            record = json.loads(Path(args.freeze_record).read_text(encoding="utf-8"))
            report = run_frozen_scientific_experiment(
                record,
                canonical_path=args.canonical,
                partition_paths={
                    "train": args.train,
                    "calibration": args.calibration,
                    "test": args.test,
                },
                config=config,
                n_bootstrap=args.bootstrap,
                n_permutations=args.permutations,
            )
        except Exception as exc:
            raise SystemExit(f"SCIENTIFIC EXPERIMENT FAILED: {exc}") from exc
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        print(json.dumps(report.to_dict(), indent=2))

    elif args.cmd == "quality":
        out = Path(args.output)
        _guard_output_paths("QUALITY AUDIT", out)
        image_root = Path(args.images)
        config_path = Path(args.config)
        out.mkdir(parents=True, exist_ok=True)

        if not image_root.exists():
            raise SystemExit(f"IMAGE ROOT NOT FOUND: {image_root}")
        if not config_path.exists():
            raise SystemExit(f"QUALITY CONFIG NOT FOUND: {config_path}")

        cfg = yaml.safe_load(
            config_path.read_text(encoding="utf-8")
        ) or {}

        config = QualityGateConfig(**cfg)

        paths = sorted(
            p for p in image_root.rglob("*")
            if p.is_file()
            and p.suffix.lower() in {
                ".jpg", ".jpeg", ".png",
                ".bmp", ".tif", ".tiff"
            }
        )

        if not paths:
            raise SystemExit(f"NO IMAGES FOUND: {image_root}")

        results = assess_paths(paths, config)
        results.to_csv(out / "quality.csv", index=False)

        status_counts = (
            results["quality_status"]
            .value_counts()
            .reindex(["PASS", "REVIEW", "FAIL"], fill_value=0)
            .astype(int)
            .to_dict()
        )

        summary = {
            "images_root": str(image_root),
            "config": str(config_path),
            "records": int(len(results)),
            "quality_status_counts": status_counts,
            "pass_rate": float(
                (results["quality_status"] == "PASS").mean()
            ),
            "review_rate": float(
                (results["quality_status"] == "REVIEW").mean()
            ),
            "fail_rate": float(
                (results["quality_status"] == "FAIL").mean()
            ),
            "raw_images_modified": False,
            "scientific_status": "engineering_audit_only",
            "note": (
                "Thresholds are engineering starting points, "
                "not clinical thresholds."
            ),
        }

        (out / "summary.json").write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8"
        )

        print(json.dumps(summary, indent=2))

    elif args.cmd == "freeze-audit":
        _guard_output_paths("FREEZE AUDIT", args.output)
        try:
            record = json.loads(Path(args.record).read_text(encoding="utf-8"))
            report = validate_frozen_benchmark_record(
                record,
                canonical_path=args.canonical,
                partition_paths={
                    "train": args.train,
                    "calibration": args.calibration,
                    "test": args.test,
                },
            )
        except Exception as exc:
            raise SystemExit(f"FREEZE AUDIT FAILED: {exc}") from exc
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        if not report["valid"]:
            raise SystemExit("FREEZE AUDIT FAILED: frozen benchmark execution remains closed.")

    elif args.cmd == "physics-audit":
        _guard_output_paths("PHYSICS AUDIT", args.output)
        df = read_canonical_csv(args.metadata)
        records = []
        for _, row in df.iterrows():
            r = row.to_dict()
            meta = {k: r.get(k) for k in (
                "image_format", "bit_depth", "exposure_us", "iso",
                "white_balance_mode", "raw_available",
                "working_distance_mm", "incidence_angle_deg"
            )}
            records.append({
                "image_id": r.get("image_id"),
                "patient_id": r.get("patient_id"),
                "biomarker": r.get("biomarker"),
                **validate_physical_capture(meta),
            })
        report = {
            "records": len(records),
            "valid_records": sum(x["valid"] for x in records),
            "invalid_records": sum(not x["valid"] for x in records),
            "principle": "Consumer RGB images are not treated as calibrated spectroscopy; tissue scattering/pathlength and camera state are explicit confounders.",
            "records_detail": records,
        }
        out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        print(json.dumps({k: report[k] for k in ("records", "valid_records", "invalid_records")}, indent=2))

if __name__ == "__main__":
    main()
