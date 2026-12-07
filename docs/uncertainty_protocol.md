# Uncertainty protocol v1

SmartBio reports uncertainty separately from point-estimation performance.

## Split-conformal intervals

A dedicated calibration partition is used to compute absolute residual scores
from a frozen prediction model. The conformal quantile is then frozen and
applied to validation, test, or external predictions without refitting.

For nominal miscoverage alpha, the interval is:

prediction +/- conformal quantile

This implementation is distribution-free under the exchangeability assumptions
of split conformal prediction. It is not a clinical confidence interval.

## Patient-level calibration unit

Images of one patient share one reference target, so their residuals are not
exchangeable with each other; only patients are. The scientific experiment
therefore calibrates and evaluates per patient:

- each patient's image predictions are reduced to their mean
  (`mean_of_image_predictions_per_patient`, `src/smartbio/patient_aggregation.py`);
  this rule is fixed and must be declared in the analysis plan, never tuned;
- the conformal quantile is computed from one absolute residual per calibration
  patient, and intervals, coverage and abstention are reported per test patient;
- a partition in which a patient has more than one reference target value is
  refused: the patient is then not a single measurement unit and no other unit
  is assumed;
- split conformal needs at least ceil((1 - alpha) / alpha) calibration units
  (9 patients at alpha = 0.10). With fewer, the valid interval is unbounded, so
  calibration is refused instead of clamping to the largest residual.

## Required reporting

Report:

- nominal coverage target (1 - alpha)
- empirical coverage
- mean and median interval width
- calibration patient count (and image count)
- test/external patient count (and image count)
- point-estimation MAE/RMSE
- subgroup/device coverage when enough data exist

Coverage alone is insufficient: very wide intervals can achieve high coverage.

## Abstention

The interval width can be used as an engineering abstention/repeat-acquisition
signal. The maximum-width threshold must be selected on training/calibration
data and frozen before test/external evaluation.

An abstention or repeat recommendation is not a clinical decision.

## Leakage controls

- The prediction model is fit without test/external data.
- The conformal quantile is fit only on the calibration partition.
- Test/external outcomes are never used to tune the interval.
- Device-held-out and patient-level separation remain mandatory.

## Scientific next step

The uncertainty layer must be evaluated on real quantitative Hb/TSB datasets
with verified patient identity, laboratory targets, acquisition metadata and
independent validation. The current public NJN classification asset cannot be
used to claim quantitative bilirubin uncertainty because its image-to-CSV
mapping is not validated.
