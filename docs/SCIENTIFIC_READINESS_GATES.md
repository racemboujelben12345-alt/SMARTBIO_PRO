# Scientific Readiness Gates

## Purpose

The dataset audit separates three different questions. A pass at one level must
not be presented as a pass at a later level.

## 1. Data integrity

`data_integrity_passed` reports the existing structural checks: image existence
and readability, exact-duplicate checks, optical quality extraction/flags, and
patient-level split separation. It is a data-integrity result only.

## 2. Quantitative eligibility

`quantitative_eligibility_passed` requires the strict contracts for:

- canonical biomarker and target units;
- target source, reference method, reference measurement identity and allowed
  reference type;
- biomarker-compatible, explicitly identified ROI geometry;
- complete acquisition state, including device, exposure, ISO, locked/manual
  white balance, working distance, incidence angle and illumination;
- patient, image and acquisition identity fields.

An acquisition ID must come from an explicit source mapping. It is not inferred
from `image_id`; if the source does not provide acquisition identity, the
quantitative gate fails closed.

A reference measurement ID may be shared by multiple images when those images
are tied to the same laboratory measurement. This does not make those images
independent; patient/acquisition/sample separation must be checked in the
separate partition-provenance audit before benchmark execution.

Exploratory ROI labels (including tongue and fingertip) may be retained during
ingestion, but they do not pass the strict quantitative ROI contract.

## 3. Benchmark eligibility versus benchmark execution

`benchmark_eligible` is true only when both data integrity and quantitative
eligibility pass. It means the dataset may proceed to a separately specified,
frozen benchmark workflow.

`benchmark_status` remains `NOT_RUN` in the dataset audit. The audit command
does not train or evaluate a model and does not produce analytical-performance
evidence.

## Interpretation

- A failed quantitative gate closes benchmark execution even if data integrity
  passes.
- Missing acquisition or target metadata is not imputed.
- A passed software gate is not evidence of analytical accuracy, clinical
  validity, or regulatory compliance.
- The old ambiguous `ready_for_ml` label is intentionally not emitted.
