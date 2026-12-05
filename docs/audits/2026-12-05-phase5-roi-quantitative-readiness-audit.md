# Phase 5 — ROI Validation and Quantitative Preflight Audit

**Audit date:** 2026-12-05  
**Audit type:** repository/source and data-layout review  
**Result:** BLOCKED — no real dataset is present in the repository snapshot  
**Benchmark status:** NOT_RUN  
**Execution enabled:** false

## 1. Scope and safety boundary

This is a readiness audit only. It inspects the repository contracts, templates, source code, tests, and tracked data-directory contents. It does not download or alter datasets, inspect private/local files, create synthetic biomedical observations, fit a model, score a frozen test set, or claim analytical/clinical performance.

The audit branch is based on the Phase 4 follow-up branch. It does not target or modify `main`.

## 2. Tracked data inventory

The tracked data layout contains only `.gitkeep` placeholders in:

- `data/raw/`
- `data/metadata/`
- `data/canonical/`
- `data/processed/`
- `data/splits/`

The repository contains the empty-header template `data/templates/quantitative_acquisition_manifest_template.csv`, but no populated acquisition manifest, canonical Hb/Bilirubin table, partition CSVs, or image files. `reports/` also contains only its placeholder.

This is consistent with `docs/data_policy.md` and `.gitignore`: raw and generated datasets are intended to remain local and are not bundled in Git.

**Conclusion:** there are zero tracked real records on which to run ROI validation or quantitative preflight. Dataset-level PASS/FAIL counts cannot be reported. The current project state is **BLOCKED_NO_DATA**, not benchmark-ready.

## 3. ROI contract review

The code defines separate target-specific ROI labels:

| Branch | Allowed ROI labels |
|---|---|
| Hemoglobin | `conjunctiva`, `nailbed` |
| Bilirubin | `forehead`, `sternum`, `abdomen` |

The deterministic ROI implementation checks integer pixel coordinates, positive image dimensions, image bounds, minimum width/height (8 px each), and ROI area fraction (1%–95%). The canonical validator also checks biomarker/ROI label compatibility and requires ROI type, coordinates, and image dimensions when strict ROI provenance is requested.

These are useful software/geometry controls. They do **not** establish that an annotator selected the correct anatomy, that the ROI is clinically representative, or that the thresholds are validated for every phone, resolution, skin/tissue condition, or acquisition protocol.

### ROI evidence still required

Before any ROI PASS can be reported, provide locally:

1. Original images with source/license provenance and stable image IDs.
2. Explicit biomarker-specific ROI annotations and image dimensions.
3. Annotation method, annotator/reviewer identity (or governed pseudonymous IDs), annotation version, and timestamp.
4. A blinded review sample or independent second annotation to quantify inter-rater/within-rater agreement where feasible.
5. Per-image geometry and boundary audit, plus a documented adjudication process for invalid/ambiguous anatomy.

No such evidence is tracked in the current repository snapshot. The manifest template records ROI type and coordinates but does not itself establish annotation correctness or inter-rater reliability.

## 4. Quantitative preflight contract review

The existing `assess_quantitative_eligibility` path is designed to fail closed on the following:

- Required identities: `patient_id`, `image_id`, and explicitly mapped `acquisition_id`.
- Biomarker/unit consistency: Hb in `g/dL`; bilirubin in `mg/dL`.
- Target provenance: target source, reference method, reference measurement ID, and supported reference type.
- Strict ROI provenance and geometry.
- Acquisition state: device model, exposure, ISO, white-balance mode, working distance, incidence angle, and illumination.
- No automatic white balance and no silent imputation of missing acquisition/reference metadata.

The Phase 3/4 frozen workflow adds a freeze record, SHA-256 checks, non-empty partition checks, string-preserving identity parsing, canonical-to-partition membership/identity/target comparison, and patient/acquisition/image overlap checks. The documented freeze guard explicitly does not certify ROI geometry, acquisition metadata, target/reference provenance, or source licensing; those gates must pass separately.

**Important separation:** a successful freeze audit is not a successful ROI/quantitative preflight. The gates must be run in order and their outputs retained independently.

## 5. Code-review findings and follow-ups

### F5-01 — No dataset available (blocking)

No actual image/manifest/canonical/split records are tracked. ROI and quantitative eligibility cannot be executed on real observations. Keep benchmark execution disabled.

### F5-02 — ROI annotation validity is not established (blocking for anatomical claims)

The current ROI code validates labels and geometry, not anatomical correctness or annotation reproducibility. Add annotation provenance and independent review evidence before describing ROIs as validated. Do not change the permitted labels or thresholds based only on this source review.

### F5-03 — Freeze metadata finite-value check needs hardening (follow-up)

In `src/smartbio/frozen_protocol.py`, `_nonempty` rejects `NaN` via the current test path, but its implementation does not explicitly reject positive or negative infinity: `pd.notna(float("inf"))` is true. The documentation says all non-finite numeric values are rejected, so the implementation and tests should be aligned with an explicit finite-number check and regression tests for both `+Inf` and `-Inf`. This is a freeze-record validation issue, not evidence that any dataset failed.

### F5-04 — ROI geometry thresholds need protocol-level justification (review)

The current defaults (8 px minimum width/height; 1%–95% image area) are engineering guardrails. Before a quantitative study, freeze these settings against the actual image-resolution/acquisition protocol and report sensitivity to reasonable alternatives. Do not present them as clinically validated thresholds.

## 6. Readiness decision

| Gate | Repository-level finding | Decision |
|---|---|---|
| Source/license provenance | Policy documented; no dataset package/manifest present | NOT VERIFIED |
| Image integrity/readability | No images present | NOT RUN |
| ROI label/geometry implementation | Code and unit tests exist | SOFTWARE CONTRACT PRESENT; DATA CHECK NOT RUN |
| Anatomical ROI correctness/reproducibility | No annotation review evidence | NOT VERIFIED |
| Target/reference provenance | Contract exists; no populated target records | DATA CHECK NOT RUN |
| Acquisition metadata | Contract and template exist; no populated records | DATA CHECK NOT RUN |
| Patient/acquisition/image partitions | Frozen guard exists; no real partition files | DATA CHECK NOT RUN |
| Freeze record and hashes | Protocol/guard exist; no real freeze artifacts | NOT RUN |
| Quantitative benchmark | No eligible real inputs; execution remains disabled | NOT_RUN |

**Overall:** `BLOCKED_NO_DATA`. Software contracts are present, but no data-level ROI validation, quantitative preflight, or benchmark execution has been demonstrated.

## 7. Safe next sequence once local data are available

1. Keep raw data local; verify source terms/license and preserve source checksums.
2. Create separate Hb and bilirubin manifests. Do not combine their targets or ROI definitions.
3. Complete explicit source-column mapping. Do not infer patient or acquisition identity.
4. Run schema discovery and canonicalization separately for each biomarker.
5. Run image/data integrity audit and strict quantitative eligibility preflight.
6. Review ROI overlays against source images; record annotation provenance and independent review.
7. Create patient-disjoint development, calibration, and frozen-test partitions; audit patient, acquisition, and image overlap.
8. Create the freeze record and run `freeze-audit` only after the upstream gates pass.
9. Stop for human review. Model fitting or frozen-test evaluation requires a separately reviewed and explicitly authorized execution step.

Do not run `scientific-experiment` or report MAE/RMSE/R²/correlation/Bland–Altman results until the relevant real-data gates have passed and the protocol is frozen.

## 8. Claim boundary

This report documents a source-code and repository-layout review only. It is not a dataset validation report, ROI annotation study, analytical performance report, clinical validation, or regulatory assessment.
