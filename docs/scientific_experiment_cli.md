# Scientific Experiment CLI

The scientific experiment engine executes one frozen quantitative benchmark from three
already validated CSV partitions: train, calibration, and frozen test.

## Preconditions

The CSVs must already satisfy the quantitative acquisition, target provenance, ROI,
identity, and partition contracts. This command does not infer missing metadata and
does not convert classification-only datasets into quantitative targets.

Required partition identity:
- patient_id
- image_id
- acquisition_id

Required target fields include:
- biomarker
- target_value
- target_unit

ROI/acquisition provenance is enforced by the downstream quantitative benchmark gate.

### Freeze binding and image content (checked before any model is built)

The CLI runs only through `run_frozen_scientific_experiment`
(`src/smartbio/scientific_experiment.py`). Before any model is built it:

1. runs the freeze audit (`validate_frozen_benchmark_record`) on `--freeze-record`,
   `--canonical` and the three partitions, and stops unless it passes;
2. requires the experiment configuration to equal the frozen one: biomarker, unit,
   `--dataset` = `dataset_name`, `--dataset-version`, `--features` =
   `ordered_feature_columns` (same names, same order), `--model` =
   `model_and_hyperparameters.model`, `--alpha` = `uncertainty_configuration.alpha`,
   `--max-interval-width` = `uncertainty_configuration.max_interval_width`
   (both absent or equal), `--seed` = `random_seed`, and `--covariates` /
   `--intercept-only-baseline` = `covariate_baseline.covariate_columns` (both
   absent, or the same names in the same order);
3. parses each partition from the exact bytes whose SHA-256 is in the freeze record,
   so a file changed after the audit is refused;
4. requires `image_path` in every partition, hashes every image file, and stops if an
   image is missing or unreadable, if the same content appears in two partitions
   (whatever its path, patient or image ID), or if one content belongs to two
   patients inside a partition, or if the same content is repeated within one patient
   (deduplicate upstream with `split --within-patient-duplicates`).

The report records `freeze_verified: true` and an `image_content_check` summary
(counts and one SHA-256 over the sorted image-ID/content-hash pairs; no patient IDs,
no per-image hashes). A report from the Python core `run_scientific_experiment`,
which skips these checks, carries `freeze_verified: false`.

### Covariate-only baseline (W3)

When the freeze record declares `covariate_baseline`, a covariate-only model
is fitted on the same partitions with the same model family, seed and
patient-level protocol, and reported in `covariate_baseline` with a
patient-level paired comparison to the optical model. Forbidden, non-numeric,
patient-varying or target-copy covariates are refused before any model is
fitted. Without a declaration the report says `"status": "not_declared"`. See
`docs/COVARIATE_ONLY_BASELINE.md`.

### Feature-table contract (checked before any model is built)

`validate_feature_table` (`src/smartbio/feature_contract.py`) runs on all three
partitions before model construction. The experiment stops if:

- a feature column is an identity, target or provenance column, or a known
  leakage column (`patient_id`, `target_value`, `quality_status`,
  `calibration_id`, `valid_fraction`, `feature_error`, NeoJaundice `Treatment`
  or `blood(mg/dL)`, ...);
- `quality_status` is missing or any row is not `PASS` (features must come from
  `features --quality-gated`);
- any row carries a `feature_error`;
- `calibration_status` is missing or not `calibrated`/`uncalibrated`;
- uncalibrated rows carry a `calibration_id`, or calibrated rows lack one;
- the partitions do not share a single calibration state;
- `--calibration-id` does not match the features (`none` for uncalibrated
  features, the exact ID otherwise).

## Execution

Example:

```bash
PYTHONPATH=src python -m smartbio.cli scientific-experiment \
  --freeze-record data/quantitative/freeze_record.json \
  --canonical data/quantitative/canonical.csv \
  --train data/quantitative/train.csv \
  --calibration data/quantitative/calibration.csv \
  --test data/quantitative/test.csv \
  --dataset experimental_ultrasound_placeholder \
  --dataset-version v1 \
  --split-protocol patient-level-train-calibration-frozen-test \
  --biomarker hemoglobin \
  --unit g/dL \
  --features mean_intensity,std_intensity,entropy \
  --model ridge \
  --calibration-id none \
  --alpha 0.10 \
  --bootstrap 2000 \
  --permutations 2000 \
  --output outputs/experiment/report.json
```

Do not use placeholder dataset names for a real study. The example only documents the
CLI contract.

## Scientific guarantees

- Model fitting uses train only.
- Split-conformal uncertainty uses calibration only.
- Frozen test is not used for model fitting, feature selection, calibration, or tuning.
- Patient, acquisition, and image/sample overlap is rejected.
- Partitions must match a passing freeze record byte for byte, and no image content may
  cross partitions or patients.
- Quantitative benchmark, ROI, acquisition, and target provenance gates remain active.
- The output is an engineering/research benchmark, not a clinical validation claim.

## Abstention

No abstention threshold is assumed by default. If interval-width abstention is desired,
set `--max-interval-width` in the biomarker's declared unit. This threshold is an
engineering decision and must be documented; it is not a clinical decision threshold.
