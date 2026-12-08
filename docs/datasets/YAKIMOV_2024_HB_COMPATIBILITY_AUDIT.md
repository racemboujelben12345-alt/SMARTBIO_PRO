# Yakimov et al. (2024) Hb Dataset — SMARTBIO_PRO Compatibility Audit

**Status:** preliminary intake/compatibility review; not approved for quantitative benchmarking  
**Date:** 2026-12-08  
**Scope:** documentation only. No dataset files are included or uploaded by this audit.

## Executive decision

The dataset is a promising candidate for a small, patient-level exploratory Hb study, but it is **not currently ready to enter the quantitative experiment pipeline**. The existing SMARTBIO_PRO contracts correctly fail closed on several fields that the dataset's CSV does not provide directly.

This document records observed archive/metadata properties and the current code-contract gaps. It does not grant data-use permission, establish clinical validity, or authorize a benchmark.

## 1. Dataset intake observations

Based on inspection of the user-provided `data.zip` and its `metadata.csv`:

- 250 metadata rows and 250 unique `PATIENT_ID` values.
- 251 JPG files were present; `photo/185.jpg` had no matching metadata row.
- The 250 metadata IDs each had a matching image filename.
- Images were 800 × 600 RGB; all inspected JPG files opened successfully.
- Metadata columns: `PATIENT_ID`, `MEASUREMENT_DATE`, `HB_LEVEL_GperL`, `NAIL_BOUNDING_BOXES`, `SKIN_BOUNDING_BOXES`.
- No missing values were observed in those five columns.
- Each row contains three nail boxes and three skin boxes.
- Hb values are recorded in g/L. Conversion to the project's expected hemoglobin unit, g/dL, is division by 10 and must be an explicit, versioned transformation.
- The archive did not contain an obvious `LICENSE`, `README`, or data-use statement. This is not evidence that the dataset is unrestricted.

The archive observations above should be reproducible from the retained local archive and a future intake manifest. The archive itself is intentionally not committed.

## 2. Existing SMARTBIO_PRO contracts

Relevant current-main modules reviewed:

- `schema.py`: canonical records include patient/image/acquisition identity, target provenance, ROI geometry, and acquisition fields.
- `roi.py`: hemoglobin quantitative ROI types currently allow `conjunctiva` and `nailbed`; `skin` is not an approved Hb ROI.
- `target_provenance.py`: quantitative targets require `target_source`, `reference_method`, `reference_measurement_id`, and `reference_type` (`laboratory` or `validated_reference`).
- `quantitative_runner.py`: quantitative preflight requires target provenance, ROI type and coordinates, image dimensions, identity fields, and a passing acquisition gate.
- `acquisition.py`: quantitative acquisition checks require explicit acquisition metadata; missing values must not be fabricated.
- `scientific_experiment.py` and `frozen_protocol.py`: experiment execution requires patient/image/acquisition identities, partition integrity, and a validated frozen record.

## 3. Compatibility matrix

| Requirement | Dataset field/evidence | Assessment |
|---|---|---|
| patient identity | `PATIENT_ID` | Available; preserve as string |
| image identity/path | `photo/{PATIENT_ID}.jpg` | Available for 250 matching rows; one orphan image |
| biomarker | Hb | Available |
| target value | `HB_LEVEL_GperL` | Available |
| target unit | g/L | Requires explicit conversion to g/dL |
| target source/reference method | Described in paper as venous laboratory Hb | Paper-level evidence; record citation and verify exact method |
| reference measurement ID | Not in CSV | Missing; do not synthesize as if it were a source ID |
| reference type | Paper describes laboratory analyzer | Candidate mapping only after source verification |
| target-to-image time delta | Not in CSV; date is hashed | Missing; do not infer |
| ROI geometry | nail and skin boxes | Coordinates require verified convention |
| approved Hb ROI type | project allows conjunctiva/nailbed | No direct approval for generic nail/skin labels |
| image dimensions | 800 × 600 observed | Available from image inspection; record method |
| acquisition metadata | not present in CSV | Incomplete at per-image level; do not fill from assumptions |
| dataset license | no license file found in archive | Unresolved; usage permission not established |

## 4. ROI coordinate warning

The coordinate values appear consistent with a nonstandard ordering when interpreted as `(y1, x1, y2, x2)`, rather than the project's `(x0, y0, x1, y1)` convention. Geometry checks alone do not establish the author's intended coordinate semantics.

**Required before extraction:**
1. Confirm coordinate ordering against the dataset's official documentation/code.
2. Confirm whether the nail boxes denote nail plate, nail bed, or another anatomical region.
3. Confirm the meaning of skin boxes and whether they are suitable for the intended optical feature definition.
4. Add explicit adapter tests with hand-checked visual examples.
5. Do not relabel `nail` as `nailbed` or `skin` as an approved Hb ROI without evidence and review.

## 5. Required blockers before quantitative evaluation

1. **License/data-use permission:** inspect the dataset record's own license and terms, not only the paper's license.
2. **Reference provenance:** document the laboratory method from the primary source and determine whether a valid reference measurement identifier exists. If not, resolve whether the contract should support a clearly documented source-row identity without pretending it is an original lab accession ID.
3. **Timing:** determine whether image-to-blood-draw time delta is available elsewhere. Otherwise preserve it as unknown and assess whether the quantitative contract can legitimately accommodate that limitation.
4. **ROI semantics:** verify coordinate order and anatomical definitions.
5. **Acquisition provenance:** distinguish protocol-level descriptions from per-image settings; never copy protocol assumptions into individual records as observed facts.
6. **Orphan image:** explain or quarantine `photo/185.jpg`; do not silently include it.
7. **Reproducible intake:** record archive checksum, metadata checksum, image inventory, and adapter version locally.

## 6. Proposed safe integration sequence

1. Keep the raw archive local and read-only; do not commit clinical images or metadata to GitHub.
2. Create a dataset-specific intake report and checksums locally.
3. Implement a dedicated adapter only after coordinate semantics and license are verified.
4. Preserve source columns and add explicit transformation/provenance columns; convert g/L to g/dL using a tested, documented operation.
5. Validate image-to-patient linkage and handle the orphan image explicitly.
6. Produce a canonical table with unknown fields left unknown.
7. Create patient-disjoint train/calibration/test partitions and audit patient, image, and content overlap.
8. Implement a real-data freeze-record builder only after the data contract is satisfied. Do not use the synthetic-only freeze builder.
9. Run tests and preflight; report failures honestly. No model metrics until all gates pass.

## 7. Explicit non-goals

- No merging with ImageHB or NeoJaundice.
- No claim of clinical validation or generalization.
- No model training, feature selection, or test-set tuning in this audit.
- No uploading of source images, patient metadata, or the ZIP archive to GitHub.
- No changes to the existing quantitative contracts in this documentation-only branch.

## 8. References to verify during intake

- Yakimov et al. (2024), *Dataset of human skin and fingernails images for non-invasive haemoglobin level assessment*, Scientific Data: https://www.nature.com/articles/s41597-024-03895-9
- Figshare dataset record: https://springernature.figshare.com/articles/dataset/25867432/1
- Associated code repository: https://github.com/biophotonics-msu/photo-haemoglobin

**Final status:** promising research candidate; intake and contract blockers remain open. Documentation-only audit; no dataset integration performed.
