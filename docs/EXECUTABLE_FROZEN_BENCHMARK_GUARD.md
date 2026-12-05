# Phase 4 — Executable Frozen Benchmark Guard

## Scope and status

This phase adds an executable pre-evaluation audit for the freeze record and
three partition files. It does not fit a model, open or score the frozen test
for predictions, or enable benchmark execution.

## Required inputs

A JSON freeze record must contain the fields listed in
`REQUIRED_RECORD_FIELDS` in `src/smartbio/frozen_protocol.py`. It must
include `canonical_table_sha256`, `development_partition_sha256`,
`calibration_partition_sha256`, and `frozen_test_partition_sha256`, matching
the Phase 3 frozen-lock schema. The CLI maps `--train`, `--calibration`, and
`--test` to those three named digests.
Partition files are CSVs containing `patient_id`, `acquisition_id`,
`image_id`, `biomarker`, and `target_unit`.

The record must declare one target branch and its canonical unit:
hemoglobin / g/dL or bilirubin / mg/dL. Unit conversions must be performed
upstream with explicit source-unit and conversion provenance.

## Run the guard

```bash
smartbio freeze-audit \
  --record freeze_record.json \
  --canonical canonical.csv \
  --train train.csv \
  --calibration calibration.csv \
  --test frozen_test.csv \
  --output freeze_audit.json
```

The command returns non-zero on any missing field, hash mismatch, empty
partition, missing/empty identity, duplicate image ID within a partition,
target/unit mismatch, or patient/acquisition/image overlap across partitions.

## Interpretation

A PASS means only that the supplied freeze record and partition identity/hash
contracts passed. It does not certify source licensing, ROI geometry, target
reference provenance, acquisition metadata, model validity, or clinical
validity; those remain separate gates.

The output deliberately retains `benchmark_status: NOT_RUN` and
`execution_enabled: false`. A human review and a separately authorized
execution workflow are still required before benchmark evaluation.
