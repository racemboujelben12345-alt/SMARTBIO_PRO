# Frozen Quantitative Benchmark Protocol v1

## Status and scope

**Status: protocol-only. Benchmark execution is disabled until a traceable dataset
passes the Phase 1 ROI/quantitative preflight and the Phase 2 scientific
readiness gates.**

This protocol defines how one target-specific SmartBio experiment is frozen
before a final evaluation. It does not assert that suitable data currently
exist, that a model has been trained, or that any benchmark has run.

The protocol is consistent with
`experimental_validation_protocol_v1.md`,
`quantitative_benchmark_gate.md`,
`provenance_leakage_audit.md`, and the existing
`run_scientific_experiment` execution path. It adds an operational freeze
sequence and a pre-registration record; it does not replace those contracts.

## 1. Separate target-specific experiments

Hb and bilirubin are two distinct experiments. Create separate canonical
tables, split manifests, feature definitions, fitted estimators, calibration
artifacts, uncertainty calibrators, predictions, and reports.

| Branch | Reference target | Unit | Permitted ROI contract |
|---|---|---|---|
| Hemoglobin | Traceable laboratory Hb/CBC | g/dL | conjunctiva or nail-bed |
| Bilirubin | Traceable laboratory total serum bilirubin (TSB), or a separately justified reference | mg/dL (canonical project unit) | forehead, sternum, or abdomen |

Do not pool targets, share labels, infer a missing unit, or transfer an ROI
contract from one branch to the other. The canonical quantitative contract
uses mg/dL for bilirubin; a source dataset in another unit must undergo an
explicit, traceable unit conversion before canonical validation. Preserve the
source value/unit and conversion provenance. A bilirubin dataset with
classification labels only is not a quantitative regression benchmark.

## 2. Partition contract

Use exactly three roles for the primary experiment:

1. **Development / train** — feature selection, preprocessing decisions,
   model fitting, and any hyperparameter selection occur here. If model
   selection is needed, use patient-grouped inner cross-validation entirely
   inside this partition.
2. **Calibration** — reserved for calibration procedures that explicitly
   require it, including split-conformal uncertainty calibration. It must not
   be used to fit the predictive estimator unless a separately documented
   protocol says so.
3. **Frozen test** — held untouched until the complete pipeline and analysis
   plan are locked. Evaluate once for the primary result.

The patient is the indivisible partitioning unit. A patient must appear in one
partition only. Before fitting, audit pairwise overlap of patient IDs,
acquisition IDs, and image/sample IDs across all three partitions. Missing or
empty identity values are a hard failure. Repeated images or acquisitions
from one patient remain in that patient's partition.

The same laboratory reference measurement may legitimately be associated
with multiple images. Preserve its identity; do not require globally unique
reference-measurement IDs and do not treat repeated images as independent
patients.

If the data cannot support three non-empty patient-disjoint partitions, stop.
Do not fall back to image-level random splitting. Document any alternative
design before inspecting evaluation outcomes.

## 3. Freeze before opening the test results

Before the frozen test is evaluated, create and retain a versioned
`benchmark_lock.yaml` (based on
`configs/frozen_benchmark_lock_v1.yaml`) that records:

- biomarker branch and target unit;
- dataset name, version, source/license, and canonical-table SHA-256;
- explicit partition-manifest path and SHA-256 for each partition;
- patient/acquisition/image identity audit result;
- ROI contract and feature column list, in fixed order;
- preprocessing and quality-gate configuration/version, including the
  SHA-256 of `configs/quality_gate/threshold_provenance_v1.yaml` and
  `configs/quality_gate/njn_v1.yaml`. Every threshold is an engineering
  choice or of unestablished provenance, none is scientifically validated;
  see `docs/QUALITY_GATE_THRESHOLD_PROVENANCE.md` for the freeze proposal;
- model family and all hyperparameters;
- the covariate-only baseline (`covariate_baseline`): covariate columns and
  the documented provenance of each, `[]` for the intercept-only baseline, or
  absent when none is declared (see `docs/COVARIATE_ONLY_BASELINE.md`);
- calibration method and calibration artifact identity;
- uncertainty method and calibration settings;
- random seed, software commit, dependency/environment record;
- primary metrics, confidence level, bootstrap/permutation settings;
- date/time and responsible operator/reviewer identifiers as permitted by
  the data-governance policy.

The existing runtime `ExperimentManifest` hashes dataset/version, split
protocol, feature set, model, calibration, uncertainty, and random seed. That
hash is useful but is **not by itself a complete data-freeze record**: it does
not replace hashes of the canonical dataset and partition files, nor the
software/environment record. Store those items alongside the runtime hash.

Any change to data, partitions, features, preprocessing, model, calibration,
uncertainty, thresholds, or analysis settings creates a new experiment
version and a new lock record. Never overwrite a previous lock or silently
reuse its benchmark identity.

## 4. Evaluation sequence

Run these gates in order and retain their outputs:

1. Source/license and dataset-version audit.
2. Canonical schema, target/reference provenance, and quantitative
   acquisition preflight.
3. Biomarker-compatible ROI type and integer ROI geometry validation.
4. Image integrity and deterministic quality assessment.
5. Patient-disjoint train/calibration/test partition audit, including
   acquisition and image identity.
6. Freeze the configuration and record all file hashes.
7. Fit preprocessing and the predictive model on development data only.
8. Fit uncertainty calibration on the calibration partition only.
9. Freeze predictions and the evaluation code before test scoring.
10. Run the quantitative benchmark once; archive predictions, metrics,
    confidence intervals, diagnostics, and the lock record.

A failed gate stops the sequence. Do not impute missing provenance or
acquisition metadata to make a dataset pass.

## 5. Primary reporting

Report, at minimum:

- MAE and RMSE in the declared target unit;
- R² and Pearson correlation as supplementary association metrics;
- Bland–Altman bias and limits of agreement;
- patient-cluster confidence intervals;
- the analysis unit: primary metrics, confidence intervals, permutation tests,
  conformal calibration, coverage and abstention count each patient once, from
  the mean of that patient's image predictions; image-level metrics are
  reported separately as diagnostics only;
- the within-patient duplicate policy: the primary analysis deduplicates
  repeated content within a patient; the exclusion of affected patients is a
  pre-registered sensitivity analysis on the same partitions (see
  `docs/exclusion_manifest.md`);
- the covariate-only baseline when declared: its metrics on the same test
  patients, and the patient-level paired difference of absolute errors
  (optical minus baseline) with its bootstrap interval. Without a declared
  baseline, no claim about what the optical features add beyond covariates is
  allowed;
- number of images/acquisitions and number of unique patients;
- uncertainty coverage, interval width, and abstention rate when uncertainty
  is enabled;
- quality-gate coverage and counts/reasons for excluded or reviewed samples;
- subgroup/device/illumination/ROI results only where sample counts support
  transparent reporting;
- manifest hash, dataset and partition hashes, and software commit.

Do not use correlation alone as evidence of agreement. Report uncertainty and
coverage alongside performance. Small subgroups must be labeled descriptive
and not over-interpreted.

## 6. Device-held-out and external validation

Device-held-out evaluation is a separate robustness experiment. Hold out the
device before fitting and remove from development every patient represented
on that held-out device. Do not describe ordinary patient-disjoint splitting
as device generalization.

External validation uses a separately identified dataset and its own frozen
evaluation record. Do not merge external data into development silently or
tune the model against external outcomes.

## 7. Stop conditions

Do not execute a quantitative benchmark when any of the following holds:

- target source/reference method/reference identity is missing or ambiguous;
- biomarker or unit is inconsistent;
- acquisition contract or ROI contract fails;
- patient, acquisition, or image identities are missing or overlap partitions;
- dataset/partition versions cannot be frozen;
- feature selection, preprocessing, model selection, calibration, or threshold
  selection has inspected frozen-test outcomes;
- an inclusion/exclusion threshold has no entry in the threshold provenance
  registry, or one marked `do_not_freeze` decides which data are analysed;
- predictions do not align exactly with frozen-test rows;
- benchmark inputs contain non-finite values;
- the data are classification-only or otherwise do not support the stated
  quantitative target.

## 8. Claim boundary

A completed software preflight means only that the documented input contracts
passed. A completed benchmark reports performance on the selected dataset and
protocol. Neither result alone establishes analytical validity, clinical
validity, diagnostic utility, or regulatory compliance.

SmartBio PRO remains a non-diagnostic research prototype. No result may be
reported until it is actually generated from traceable data and independently
reviewed.
