# Covariate-only baseline (W3)

Status: implemented as a **generic, declaration-driven mechanism**. No
NeoJaundice covariate is enabled (decision of 2026-12-07; see section 5).

## 1. Purpose

An optical model is informative only if it predicts the target better than
what non-optical covariates (e.g. postnatal age, gestational age, weight)
already predict. The covariate-only baseline is fitted and evaluated **beside**
the optical model, on exactly the same frozen partitions and patients, so the
report shows what the optical features add.

A better optical model than the baseline is a descriptive comparison of two
frozen models on one dataset. It is not a validation of the data, the target or
the device.

## 2. Declaration (freeze record)

The baseline runs only when the freeze record declares it. No covariate is ever
chosen by the software.

```json
"covariate_baseline": {
  "covariate_columns": ["postnatal_age_h", "birth_weight_g"],
  "covariate_provenance": {
    "postnatal_age_h": "source, unit and timing relative to the measurement",
    "birth_weight_g": "source, unit and timing relative to the measurement"
  }
}
```

- `covariate_columns: []` declares the **intercept-only** baseline: the mean
  of the training targets, the reference any model must beat. Like the optical
  model, it is fitted on training **images**, so it is the mean over training
  images: a patient with more images weighs more. Its predictions are then
  averaged per patient like every other prediction (W5).
- Every declared covariate needs a non-empty provenance text: source, unit and
  timing relative to the measurement. The text is copied into the report with
  `provenance_verified_by_software: false`; the software cannot check it.
- Absent or `null`: no baseline; the report says `"status": "not_declared"` and
  cannot support any claim about what the optical features add.
- CLI: `--covariates a,b` (same names, same order as the record) or
  `--intercept-only-baseline`. A mismatch with the record is refused.

## 3. Refusals (all before any model is fitted)

| Rule | Why |
|---|---|
| Names of identity, target, reference, provenance, ROI geometry, acquisition metadata, quality-gate, optical-feature and split columns are refused, case-insensitively | Identifiers and split variables leak the partition; acquisition/ROI columns belong to the optical pipeline (E3), not to a covariate-only model |
| Known target encodings are refused (NeoJaundice `Treatment`, `blood(mg/dL)`) | `Treatment` is defined from the target |
| A column used by the optical model cannot be a covariate | The baseline must not see optical features |
| Values must be finite numbers in every partition | Categories must be encoded numerically upstream, and missing-data handling must be decided upstream and documented; nothing is imputed here |
| Values must be constant within each patient | Covariates are patient-level characteristics; an image-level column could carry optical information |
| A covariate identical to `target_value` is refused | Trivial target copy |
| The configuration must equal the record's declaration | The experiment runs exactly what was frozen |

The freeze audit (`freeze-audit`, `validate_frozen_benchmark_record`) already
reports a malformed or forbidden declaration. The declaration rules (trimmed,
unique names; exactly one non-empty provenance text per covariate) are enforced
by `CovariateBaselineSpec` itself, so they also hold for a baseline passed
directly to the Python core `run_scientific_experiment`. Such a run is not
frozen: the report and its `covariate_baseline` block both carry
`freeze_verified: false`; only `run_frozen_scientific_experiment` (the CLI) sets
them to `true`.

These rules cannot detect a covariate that encodes the target or an optical
measurement under an innocent name. That remains the responsibility of the
documented provenance.

## 4. Evaluation (same protocol as the optical model)

- Same partitions (hash-verified), patients, model family (`--model`; the
  intercept-only baseline uses the training mean), random seed, alpha and
  abstention width as the optical model.
- The design matrix is built only from the declared covariate columns.
- Patient-level split-conformal calibration on the calibration partition; all
  metrics, cluster-bootstrap intervals and permutation tests count each patient
  once (mean of the patient's image predictions), as in W5.
- `paired_comparison`: per test patient, absolute error of the optical model
  minus absolute error of the baseline; mean difference and a 95% bootstrap
  interval over patients. Negative values mean smaller optical errors. This is
  descriptive: it carries no p-value and no decision threshold. The block
  records how the interval was computed: `confidence_interval_method`
  (`percentile`: quantiles of the resampled mean differences), `confidence`,
  `n_bootstrap` and the generator seed `random_seed` (the experiment's seed).

The report's `covariate_baseline` block holds the covariates and their declared
provenance, `freeze_verified`, the model, `test_metrics`, `cluster_ci`,
`uncertainty` (same fields as the optical model's), `abstained_test`, its own
`manifest_hash` and `paired_comparison`.

## 5. NeoJaundice (2026-12-07): no covariate enabled

The canonical NeoJaundice table carries no covariate: the adapter keeps only
the target. The published CSV (`chd_jaundice_published_2.csv`) has four
candidates. All are constant within each patient, but none has a documented
unit or measurement time:

| Column | Observed | Missing | Undocumented |
|---|---|---|---|
| `gender` | M / F | 0 | coding source |
| `gestational_age` | 30–42 | 0 | unit (weeks assumed) |
| `weight` | 1,690–5,290 | 0 | unit (grams assumed); birth weight or weight on the imaging day |
| `age(day)` | 0.1–34 | 6 rows (2 patients) | time point: imaging or blood test |

`Treatment` and `blood(mg/dL)` are never covariates.

Decision: until units and timing are documented, no NeoJaundice covariate is
declared. The intercept-only baseline needs no covariate and may be declared.
Enabling a covariate later requires:

1. a documented source, unit and time point;
2. a missing-data rule fixed before any test result is seen;
3. adding the columns to the canonical table in a versioned way;
4. a new freeze record.

NeoJaundice remains not quantitatively validated in any case.
