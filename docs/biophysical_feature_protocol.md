# Biophysical feature protocol v1

This layer converts an explicit anatomical ROI into interpretable optical and
color features. It is an engineering feature layer, not a clinical biomarker
inversion.

## Feature groups

- **Linear RGB:** sRGB-coded images are linearized before quantitative color operations.
- **Chromaticity:** each linear channel is divided by total linear RGB energy.
  This can reduce sensitivity to common multiplicative intensity changes but
  may also remove useful intensity information.
- **Channel ratios:** R/G, R/B and G/B are dimensionless color features.
- **Relative optical density:** -ln(I/I0) is available only with an explicit
  matched reference image. This is a relative feature, not an absolute
  absorption coefficient.

## Physical guardrails

- JPEG/sRGB values are not calibrated spectral irradiance.
- No extinction coefficients are hard-coded.
- No absolute hemoglobin or bilirubin concentration is inferred here.
- Reference features require controlled geometry and a valid reference.
- Acquisition metadata and the Quality Gate remain upstream requirements.
- Feature extraction never modifies source images.
- Hb and bilirubin remain separate modeling branches.

## Identifiability

RGB provides at most three measured channels. An unconstrained four-or-more
chromophore inversion is therefore underdetermined. Future inversion must
report rank and conditioning and use externally sourced optical constants.

## Experimental comparison plan

E0: linear RGB baseline.
E1: linear RGB + chromaticity.
E2: linear RGB + channel ratios.
E3: E1/E2 + acquisition-quality covariates.
E4: reference-based relative OD only when a valid reference campaign exists.

All transformations and feature-selection decisions must be learned or fixed
using training/calibration data only; validation, test and external data use
the frozen pipeline.

A predictive gain is not by itself evidence of a physiological mechanism.
Performance, uncertainty, device-held-out robustness and external validation
must be reported separately.

## Quality-gated feature dictionary (v1.1)

Implemented by `extract_quality_gated_features()` (`src/smartbio/features.py`)
and `features --quality-gated` in the CLI.

### Processing order

1. Biomarker/ROI contract (`validate_roi_type`): bilirubin → forehead, sternum,
   abdomen; Hb → conjunctiva, nailbed. Missing or incompatible ROI → rejected.
2. Input check: non-empty HxWx3, finite values, codes in [0, 255].
3. Saturation mask: a pixel is invalid if any channel is ≤ 1 or ≥ 254
   (`OpticalPreprocessConfig.low_code/high_code`).
4. sRGB linearization (IEC 61966-2-1 inverse transfer):
   `c = code/255`; `lin = c/12.92` if `c ≤ 0.04045`, else `((c+0.055)/1.055)^2.4`.
5. Optional channel gains `g = (g_R, g_G, g_B)`, finite and ≥ 0, applied after
   linearization; allowed only with a non-empty `calibration_id`.
6. Quality gate: `valid_fraction ≥ min_valid_fraction` (default 0.80) → PASS,
   otherwise FAIL. A FAIL ROI raises an error and yields **no features**.
7. Features are computed on the N valid pixels only.

### Feature classes

| Class | Features |
|---|---|
| Raw optical measurement | none exported (8-bit codes are camera-encoded) |
| Normalized optical measurement | `linear_*`, `chrom_*`, ratios |
| Derived biophysical feature | none in v1.1 (relative OD refused in the gated path) |
| Reference laboratory measurement | `target_value` (TSB / lab Hb), never computed from images |
| Provenance (not model inputs) | `biomarker`, `roi_type`, `quality_status`, `calibration_id`, `calibration_status`, `valid_fraction`, `saturation_fraction`, `n_valid_pixels` |

### Dictionary

Notation: `L_k,i` = linear value of channel k ∈ {R, G, B} at valid pixel i
(after optional gains); N = number of valid pixels; ε = 1e-8.

| Feature | Meaning | Formula | Unit | Expected range | Invalid behaviour |
|---|---|---|---|---|---|
| `linear_r_mean`, `linear_g_mean`, `linear_b_mean` | Mean linearized camera signal per channel | `mean_i L_k,i` | dimensionless, relative | [0, 1] without gains; [0, max g_k] with gains | non-finite → row rejected |
| `linear_total_mean` | Overall linear brightness | `Σ_k linear_k_mean` | dimensionless | [0, 3] without gains | idem |
| `linear_r_std`, `linear_g_std`, `linear_b_std` | Within-ROI spatial heterogeneity (texture, specular residue, illumination gradient) | population std of `L_k,i` | dimensionless | [0, 0.5] without gains | idem |
| `chrom_r_mean`, `chrom_g_mean`, `chrom_b_mean` | Pixel-wise chromaticity: color balance independent of a common multiplicative intensity | `mean_i ( L_k,i / max(Σ_k L_k,i, ε) )` | dimensionless | [0, 1], sum ≈ 1 | idem |
| `r_over_g`, `r_over_b`, `g_over_b` | Inter-channel ratios of ROI means; yellow skin (bilirubin absorbs in blue) is expected to raise `r_over_b` and `g_over_b` — hypothesis, not validated here | `linear_a_mean / max(|linear_b_mean|, ε)` | dimensionless | (0, +∞); typically 0.2–10 | denominator → ε; non-finite → row rejected |

### Requirements and limits

- **Calibration:** features are device/illumination dependent. Without gains
  the row is labelled `calibration_status = uncalibrated`; comparisons across
  devices or sessions are then not quantitative. Gains must be fitted on
  training/calibration data only.
- **Calibration traceability:** a `calibration_id` and channel gains are
  accepted only together. In `extract_dataset(..., quality_gated=True)` the
  gains are read from the metadata columns `calibration_gain_r`,
  `calibration_gain_g` and `calibration_gain_b` (all three or none). A row with
  a `calibration_id` but no gains, gains but no `calibration_id`, partial gains,
  or non-finite/negative gains is recorded as `quality_status = FAIL` with an
  explicit `feature_error`. An uncalibrated row therefore never carries a
  calibration ID.
- **Quality:** only PASS ROIs enter the feature dataset; FAIL rows keep
  `quality_status = FAIL` and an explicit `feature_error`, never imputed values.
- **Expected ranges** are mathematical bounds of the formulas, not clinical or
  physiological reference ranges.
- None of these features is a validated biomarker. Their association with TSB or
  laboratory Hb must be established on patient-disjoint data and reported with
  agreement metrics, not correlation alone.
