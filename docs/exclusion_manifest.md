# Exclusion manifest (content-level, SHA-256)

## Purpose

Some datasets contain the same image file under more than one patient (exact
byte-for-byte duplicates). A patient-level split cannot keep such content apart,
and the copies usually carry different targets. The exclusion manifest removes
**every copy** of such content from processing, explicitly and traceably.

It never chooses a patient as the "owner" of a conflicting image, and it never
modifies or deletes the original files: excluded rows are only filtered out of
the in-memory table.

## Files

| File | Where | Content |
|---|---|---|
| `configs/exclusions/exclusion_manifest.template.csv` | repository | header only, no data |
| real manifest, e.g. `data/metadata/exclusions/neojaundice_exclusions.csv` | **local only** (`data/metadata/*` is git-ignored) | dataset-specific hashes |

Never commit a real manifest. `exclusions-draft` refuses to write to a path that
git would track.

## Columns

| Column | Required | Rule |
|---|---|---|
| `sha256` | yes | 64 lowercase hex characters; unique in the manifest |
| `status` | yes | `under_investigation` (conflict not yet resolved) or `confirmed_exclusion` (reviewed, exclusion confirmed). Both exclude all copies. |
| `reason` | yes | `cross_patient_exact_duplicate` |
| `date_recorded` | yes | ISO date `YYYY-MM-DD`, not in the future |
| `expected_copies` | yes | integer >= 2: number of dataset rows whose file has this hash |
| `notes` | no | free text. Do not write patient identifiers or clinical data. |

## Validation (fail-closed)

The manifest is refused as a whole, with every problem listed, if:

- a column is missing or unknown, a value is malformed, or a hash appears twice;
- a hash is not found among the dataset files;
- the number of files with that hash differs from `expected_copies` (files changed);
- a `cross_patient_exact_duplicate` entry is not actually shared by more than one
  patient (ambiguous entry).

## Pipeline integration

- `split --exclusions PATH`: hashes every image, refuses missing/unreadable
  images, validates and applies the manifest, then refuses if any cross-patient
  conflict remains unresolved. Without a manifest, any conflict is refused.
- `features --exclusions PATH`: applies the manifest; with `--quality-gated`, any
  unresolved cross-patient conflict is refused.
- `audit --exclusions PATH`: audits the dataset after exclusion and records the
  aggregate summary under `exclusions` in `FINAL_DATA_AUDIT.json`.
- `exclusions-draft --metadata CANONICAL --output LOCAL_PATH`: lists every
  current conflict as `under_investigation`. It never overwrites an existing file.

Summaries contain counts only (entries, excluded groups/images, by status and
reason, conflicts before/unresolved, rows kept): no patient IDs and no hashes.

## Limits

- Exact duplicates only (same bytes). Near-duplicates (re-encoded, resized or
  cropped copies) are not detected.
- Duplicates within one patient are not excluded; they stay in one partition but
  still fail the audit's `exact_duplicate_free` check.
- Excluding conflicting images does not make a dataset benchmark-ready: target
  provenance, ROI and acquisition contracts still apply.
