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
- Duplicates within one patient are not manifest exclusions (a manifest entry
  for them is refused); they are handled by the within-patient policy below and
  still fail the audit's `exact_duplicate_free` check.

## Within-patient duplicates (W2)

The same content repeated for one patient cannot leak across a patient-level
split, but it is a pseudo-replicate: it would count twice in training and in the
patient's mean prediction. It is resolved in memory, never in the files or the
manifest:

- `split` (default `--within-patient-duplicates deduplicate`, primary analysis):
  keeps one copy per patient and content, the one with the smallest `image_id`.
- `split --within-patient-duplicates exclude-patients` (sensitivity analysis):
  splits exactly as the primary analysis, then removes every affected patient
  from its partition. All other patients keep their primary-analysis partition,
  so a difference between the two analyses comes only from the exclusion.
- `features` deduplicates the same way; `audit` removes nothing and reports
  `within_patient_duplicate_patients`.
- `scientific-experiment` refuses partitions that still repeat content within a
  patient (`image_content_check`).

Summaries report counts only (`within_patient_duplicate_groups`,
`within_patient_affected_patients`, `within_patient_rows_removed`,
`within_patient_patients_removed`). Declare both analyses in the freeze record's
`analysis_plan` before any evaluation; each needs its own partitions and freeze
record.
- Excluding conflicting images does not make a dataset benchmark-ready: target
  provenance, ROI and acquisition contracts still apply.
