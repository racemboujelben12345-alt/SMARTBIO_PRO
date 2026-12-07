# Quality-gate and ROI threshold provenance (W6)

Status: audit record and **freeze proposal** for the frozen quantitative
protocol V1. Nothing here is a methodological decision: every freeze in
section 5 awaits explicit human/scientific approval.

Machine-readable registry: `configs/quality_gate/threshold_provenance_v1.yaml`.
`tests/test_threshold_provenance.py` fails if a registered value differs from
the value the code or `configs/quality_gate/njn_v1.yaml` actually uses, if a
new threshold parameter is added without being registered, or if a threshold
is missing from the tables below.

## 1. Method

Audit of 2026-12-07, branch `fix/w6-quality-gate-threshold-provenance`
(base `2d491b9`):

- each value located in code/configuration and every call site listed;
- `git blame` and `git log -S` on each value, commit messages read;
- tests, docs, `scripts/`, `notebooks/` and `reports/` searched for a
  derivation (script, notebook, analysis report, citation);
- read-only check of where the image-gate thresholds fall in the gate's own
  metrics on the 2,235 local NeoJaundice images (567 x 567 px). Outputs were
  written outside the repository; no data were modified.

**Result: no threshold has a recorded derivation, citation or validation
study.** No value below is scientifically or clinically validated. Being
tested in code proves only that the code uses the value, not that the value
is right.

Provenance classes: `publication`, `experimental_validation`,
`empirical_data_analysis` (each requires a verifiable reference),
`engineering_choice`, `unknown` (= *provenance non établie*). No threshold
currently qualifies for any of the first three classes.

## 2. Thresholds that decide which data reach a model

These run on the quality-gated feature path
(`features --quality-gated`, `extract_quality_gated_features`) and in every
ROI-contract check (validator, experimental intake, benchmark gate,
quantitative runner, `optical-audit`).

| ID | Value | Unit | Location | Rule | Provenance | Evidence level | Limits | Action needed | V1 proposal |
|---|---|---|---|---|---|---|---|---|---|
| `optical.min_valid_fraction` | 0.80 | fraction of ROI pixels not clipped | `optical_pipeline.py` `OpticalPreprocessConfig` | ROI PASS if valid_fraction >= 0.80, else FAIL (no features) | engineering_choice (round value, f68377d) | none | Untestable on NeoJaundice: no validated ROI yet (B3) | Pre-register a sensitivity analysis (alternative values to be decided) on train/calibration data only | freeze_with_sensitivity |
| `optical.cli_min_valid_fraction` | 0.80 | same | `cli.py` `optical-audit --min-valid-fraction` | CLI default, kept equal to the above | engineering_choice (ac69e0e) | none | Duplicate default | Keep equal (tested) | freeze_with_sensitivity |
| `optical.low_code` | 1 | 8-bit code, inclusive | `OpticalPreprocessConfig.low_code` | pixel with any channel <= 1 is clipped | engineering_choice (f68377d) | none | JPEG camera pipeline already alters codes near 0/255 | None beyond freezing | freeze_provisional |
| `optical.high_code` | 254 | 8-bit code, inclusive | `OpticalPreprocessConfig.high_code` | pixel with any channel >= 254 is clipped | engineering_choice (f68377d) | none | as above | None beyond freezing | freeze_provisional |
| `optical.saturation_mask_low` | 1 | 8-bit code | `optical.py` `saturation_mask(low=1)` | helper default; equals `low_code` | engineering_choice (4ba8cfc) | none | Duplicate default | Keep equal (tested) | freeze_provisional |
| `optical.saturation_mask_high` | 254 | 8-bit code | `optical.py` `saturation_mask(high=254)` | helper default; equals `high_code` | engineering_choice (4ba8cfc) | none | Duplicate default | Keep equal (tested) | freeze_provisional |
| `roi.min_width` | 8 | pixels | `roi.py` `validate_roi_geometry` | reject ROI if width < 8 | engineering_choice (32faac6) | none | Says nothing about anatomical correctness | None beyond freezing | freeze_provisional |
| `roi.min_height` | 8 | pixels | `roi.py` `validate_roi_geometry` | reject ROI if height < 8 | engineering_choice (32faac6) | none | as above | None beyond freezing | freeze_provisional |
| `roi.min_area_fraction` | 0.01 | ROI area / image area | `roi.py` `validate_roi_geometry` | reject ROI if area fraction < 0.01 | engineering_choice (32faac6) | none | At 567 x 567 px the minimum is ~3,215 px (~57 x 57 px); never checked against real annotated ROIs | Check against the first validated ROI set (B3) before freezing; report ROIs rejected | freeze_with_sensitivity |
| `roi.max_area_fraction` | 0.95 | ROI area / image area | `roi.py` `validate_roi_geometry` | reject ROI if area fraction > 0.95 | engineering_choice (32faac6) | none | as above | None beyond freezing | freeze_provisional |

## 3. Image-level quality gate "NJN v1" (`smartbio quality`)

`src/smartbio/quality/gate.py` and `configs/quality_gate/njn_v1.yaml`. This
gate is an **audit command only**: its PASS/REVIEW/FAIL status does not filter
the feature or model path. The config itself states "Engineering audit
starting points; NOT clinical thresholds. For ML evaluation, fit thresholds on
training/calibration data only." — and no such fit was ever recorded.

| ID | Value | Unit | Rule | Provenance | Evidence level | Behaviour on local NeoJaundice (2,235 images) | Limits | Action needed | V1 proposal |
|---|---|---|---|---|---|---|---|---|---|
| `gate.low_sharpness` | 1454.422186 | grey-level variance | flag if < value | **unknown — provenance non établie** (3fc435c) | none | flags 0 images (observed min 2,040); matches no standard percentile | Measures global grey variance, not focus | Establish provenance or re-derive on a training partition by a preserved script | do_not_freeze |
| `gate.high_illum_cv` | 0.35052719712257385 | CV of 10 x 10 block means | flag if > value | **unknown — provenance non établie** (3fc435c as 0.350527; full float in 650e0c5) | none | flags 364 images (16.29%); matches no standard percentile | Mixes illumination with scene structure | as above | do_not_freeze |
| `gate.high_saturation` | 0.010814 | fraction of RGB values <= 5 or >= 250 | flag if > value | **unknown — provenance non établie** (3fc435c) | none | flags 2,152 images (96.29%) | Named "saturation", measures clipping | as above | do_not_freeze |
| `gate.low_dynamic_range` | 172.0 | p99 - p01 of RGB codes | flag if < value | **unknown — provenance non établie** (3fc435c) | none | flags 2 images (0.09%) | Whole image, not the ROI | as above | do_not_freeze |
| `gate.low_clip_code` | 5 | 8-bit code | value <= 5 counts as dark-clipped | engineering_choice (3fc435c) | none | — | Differs from optical path (<= 1) | Harmonise or document the difference | descriptive_only |
| `gate.high_clip_code` | 250 | 8-bit code | value >= 250 counts as bright-clipped | engineering_choice (3fc435c) | none | — | Differs from optical path (>= 254) | as above | descriptive_only |
| `gate.dynamic_range_percentiles` | [1, 99] | percentiles | dynamic_range = p99 - p01 | engineering_choice (3fc435c) | none | — | All channels pooled | — | descriptive_only |
| `gate.illumination_grid` | 10 | blocks per side | illum_cv grid; images < 10 px flagged | engineering_choice (3fc435c, cf9f14c) | none | — | Resolution dependent | — | descriptive_only |
| `gate.status_rule` | 0 flags PASS, 1 REVIEW, >= 2 FAIL | flag count | status | engineering_choice (3fc435c) | none | 77 PASS, 1,798 REVIEW, 360 FAIL | Inherits the unknown thresholds | — | do_not_freeze |

The NeoJaundice figures describe these thresholds; they do **not** justify or
replace them, and they must not be used to tune them (NeoJaundice is not a
quantitatively validated dataset).

## 4. Dataset-audit sanity bounds (`smartbio audit`)

`src/smartbio/audit.py` `quality()`; feeds the audit's `optical_quality_gate`
check. On local NeoJaundice images all four flags pass for 100% of images, so
none of these bounds is currently binding.

| ID | Value | Unit | Rule | Provenance | Evidence level | V1 proposal |
|---|---|---|---|---|---|---|
| `audit.min_brightness` | 15.0 | mean grey level | pass if 15 <= mean <= 240 | engineering_choice (4ba8cfc) | none | descriptive_only |
| `audit.max_brightness` | 240.0 | mean grey level | see above | engineering_choice (4ba8cfc) | none | descriptive_only |
| `audit.min_contrast` | 5.0 | grey std | pass if std >= 5 | engineering_choice (4ba8cfc) | none | descriptive_only |
| `audit.min_blur` | 20.0 | Laplacian variance | pass if >= 20 | engineering_choice (4ba8cfc) | none | descriptive_only |
| `audit.max_saturation_fraction` | 0.25 | fraction of pixels with HSV S >= 250 | pass if <= 0.25 | engineering_choice (4ba8cfc) | none | descriptive_only |
| `audit.hsv_saturation_code` | 250 | HSV S (0-255) | pixel saturated if S >= 250 | engineering_choice (4ba8cfc) | none | descriptive_only |

## 5. Freeze proposal for the quantitative protocol V1

Proposed, **not decided**:

1. **Freeze as provisional engineering guardrails** (values unchanged):
   `optical.low_code`, `optical.high_code` and their helper duplicates,
   `roi.min_width`, `roi.min_height`, `roi.max_area_fraction`. The lock record
   must call them "engineering choices, not scientifically validated".
2. **Freeze with a pre-registered sensitivity analysis**:
   `optical.min_valid_fraction` (and its CLI duplicate) and
   `roi.min_area_fraction`. Alternative values must be fixed in
   `analysis_plan` before any test result is opened and chosen from
   training/calibration data only.
3. **Do not freeze; do not use for V1 inclusion/exclusion**: the four
   `gate.*` thresholds of unknown provenance and `gate.status_rule`. Using the
   NJN v1 gate in V1 first requires its provenance or a re-derivation on a
   training partition by a preserved, versioned script.
4. **Descriptive only**: `audit.*` bounds and `gate.*` metric constants.
5. Record in the lock record (`preprocessing_and_quality_gate_version`) the
   SHA-256 of `configs/quality_gate/threshold_provenance_v1.yaml` and of
   `configs/quality_gate/njn_v1.yaml`, plus the software commit. Any change
   to a threshold creates a new experiment version (protocol section 3).

## 6. Decisions still required

- Approve or amend the proposal in section 5.
- Origin of the four NJN v1 gate values: ask the author of commit 3fc435c
  which data, statistic and script produced them. Until answered they stay
  *provenance non établie*.
- What "NJN" designates (dataset, device, version).
- Whether V1 uses the NJN v1 image gate at all, or only the ROI valid-fraction
  gate.
- Alternative values for the sensitivity analyses in section 5.2.
- Whether to harmonise clipping definitions (gate <= 5 / >= 250 versus optical
  path <= 1 / >= 254).
- Whether the `gate.low_sharpness` metric (global variance) should be replaced
  by a focus measure. That would be a method change and a new gate version,
  not part of W6.
