# NeoJaundice — Manual ROI Pilot (2026-12-07)

## 1. Scope

This document records a local exploratory manual ROI annotation pilot
on a subset of the NeoJaundice image dataset.

The pilot is an annotation and image-measurement workflow review.
It is not an anatomical validation study, biomarker validation study,
clinical performance evaluation, or regulatory assessment.

Raw images, annotations, and generated measurement reports remain local
and are not included in the Git repository.

## 2. Dataset subset

| Item | Recorded value |
|---|---:|
| Canonical metadata images | 2,235 |
| Annotated images | 36 |
| Unique patients | 12 |
| Images per selected patient | 3 |
| Annotation status | 36 annotated |
| Image dimensions | 567 × 567 |
| Missing image files in subset audit | 0 |
| Dimension mismatches | 0 |
| Duplicate annotation image IDs | 0 |

The subset was selected from the first 12 distinct patient IDs in
canonical metadata order. It is a convenience/pilot subset, not a
random or representative sample of the dataset.

## 3. Annotation protocol

The manual annotation tool is:

`scripts/neojaundice_manual_roi.py`

Each image was annotated using four manually selected polygon corners:

1. Top-left
2. Top-right
3. Bottom-right
4. Bottom-left

The annotation contract records:

- ROI type: `skin_aperture_image_space`
- Method: `manual_four_corner_polygon`
- Coordinate system: `original_image_pixels_xy`
- Point order: `clockwise_from_top_left`

The ROI represents an image-space skin aperture region. The annotation
does not establish a validated anatomical site or a clinically
standardized measurement region.

## 4. Annotation and geometry audit

Recorded audit results:

- 36 annotation records.
- 12 unique patients.
- 36 records with status `annotated`.
- No duplicate annotation IDs.
- All referenced image files were found.
- All image dimensions matched the annotation records.
- Four points were present in each annotation.
- The separate geometry and image-integrity audit reported zero errors.

These checks establish structural and geometric consistency only.
They do not establish visual boundary correctness, inter-rater
agreement, or clinical validity.

## 5. Erosion sensitivity analysis

The local exploratory analysis contains measurements at:

`0, 2, 4, 6` pixels of erosion.

The retained CSV contains 144 rows: 36 images × 4 erosion conditions.

The reported mean absolute RGB change relative to the 0-pixel
condition is:

| Erosion | Mean absolute RGB change |
|---:|---:|
| 2 px | 0.495 |
| 4 px | 0.924 |
| 6 px | 1.349 |

The report also records patient-level and image-level sensitivity
summaries.

These values are descriptive results from the existing local CSV.
The original analysis implementation and its complete parameter
configuration have not yet been preserved as a standalone executable
script. Therefore, exact computational reproducibility from raw images
has not yet been established.

The erosion conditions are exploratory sensitivity conditions.
They are not corrected annotations, and the results do not establish
that erosion improves measurement quality.

## 6. Local artifacts

The following artifacts are retained locally:

- `reports/neojaundice_manual_roi/annotations.json`
- `reports/neojaundice_manual_roi/roi_quality/roi_erosion_sensitivity.csv`
- `reports/neojaundice_manual_roi/roi_quality/ROI_QUALITY_SENSITIVITY_REPORT.md`

A pre-documentation backup was created under:

`reports/neojaundice_manual_roi/backup_before_documentation/`

The backup copies were verified against the originals using SHA-256.

These paths are local artifacts and are excluded from Git by the
current repository ignore policy.

## 7. Limitations

- Only 12 patients and 36 images were annotated.
- Patient selection followed metadata order and was not randomized.
- Independent visual review of every annotation is not yet complete.
- Inter-rater and intra-rater agreement have not been measured.
- No calibrated color reference or ground-truth skin-color measurement
  is available in this pilot.
- RGB stability under erosion does not establish biomarker accuracy.
- The ROI does not establish anatomical correctness.
- The previous erosion computation is not yet independently
  reproducible from a preserved analysis script.
- No model training, benchmark evaluation, or clinical validation is
  reported here.

## 8. Validation status

| Evidence area | Status |
|---|---|
| Annotation structure | PASS |
| Image existence and dimensions | PASS |
| Recorded polygon geometry audit | PASS |
| CSV structural consistency | PASS |
| Report-to-CSV numerical consistency | PASS |
| Independent visual review of all images | PENDING |
| Inter-rater agreement | NOT ASSESSED |
| Exact raw-image analysis reproducibility | NOT ESTABLISHED |
| Anatomical validity | NOT ESTABLISHED |
| Clinical validity | NOT ESTABLISHED |

**Overall status: EXPLORATORY MANUAL ROI PILOT ONLY.**

This update supplements the repository-level Phase 5 readiness audit.
It does not retroactively change that audit's historical scope or
claim that the quantitative benchmark is ready.
