# Phase 4 — Executable Frozen Benchmark Guard

## Scope and status

This phase adds an executable pre-evaluation audit for the freeze record,
canonical table, and three partition files. It does not fit a model, open or
score the frozen test for predictions, or enable benchmark execution.

## Required inputs

A JSON freeze record must contain the fields listed in
`REQUIRED_RECORD_FIELDS` in `src/smartbio/frozen_protocol.py`. Required values
must be present and non-empty; scalar nulls and all non-finite real numeric values
(`NaN`, positive infinity, or negative infinity) are rejected, including NumPy real scalars. It must
include `canonical_table_sha256`, `development_partition_sha256`,
`calibration_partition_sha256`, and `frozen_test_partition_sha256`, matching
the Phase 3 frozen-lock schema. The CLI maps `--train`, `--calibration`, and
`--test` to those three named digests.

Partition files are CSVs containing `patient_id`, `acquisition_id`,
`image_id`, `biomarker`, `target_unit`, and `target_value`. Identity columns
are read as strings so leading zeroes and other textual identifier details are
preserved exactly; for example, `001` is not treated as `1`. The canonical
table must contain `patient_id`, `acquisition_id`, `image_id`,
`biomarker`, `target_unit`, and `target_value`; all identity values must
be non-empty and `image_id` must be unique. Acquisition identity is compared
for every partition row, not treated as optional.

## Canonical-to-partition integrity

Every partition image ID must exist in the hash-verified canonical table.
For each matched image, the guard compares patient and acquisition
identity, biomarker, target unit, and target value. Duplicate canonical image IDs are rejected because they make a
partition row ambiguous. Hash-matched partition files are not accepted merely
because their IDs are mutually disjoint: their rows must resolve back to the
canonical source table.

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
partition, missing/empty identity or target values, duplicate image ID within a partition,
duplicate canonical image ID, unknown partition image ID, canonical/partition
identity or target mismatch, target/unit mismatch, or patient/acquisition/image
overlap across partitions.

## Interpretation

A PASS means only that the supplied freeze record, canonical membership,
partition identity, and hash contracts passed. It does not certify source
licensing, ROI geometry, target/reference provenance, acquisition metadata,
model validity, or clinical validity; those remain separate gates.

The output deliberately retains `benchmark_status: NOT_RUN` and
`execution_enabled: false`. A human review and a separately authorized
execution workflow are still required before benchmark evaluation.

## Binding to experiment execution

`scientific-experiment` reruns this guard itself (`--freeze-record`,
`--canonical`) and refuses to fit a model unless it passes, the experiment
configuration equals the frozen one, and the partition bytes it parses are the
hash-verified ones. It also hashes every image file and refuses identical
content across partitions or patients. See `docs/scientific_experiment_cli.md`.
A passing freeze audit still does not authorize execution on its own.
