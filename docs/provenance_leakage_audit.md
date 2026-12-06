# Partition Provenance & Leakage Audit v1

Every quantitative benchmark must establish that evaluation identities are
independent from development identities.

## Required identities

Each partition should carry patient_id, acquisition_id, and sample_id.

## Fail-closed checks

For every pair of partitions, the audit checks:

1. patient overlap
2. acquisition overlap
3. sample overlap

Any overlap is reported explicitly. A benchmark should not be interpreted as
valid until the cause is investigated and the partitioning decision is
documented.

## Why all three levels

Patient-level separation prevents repeated observations from crossing
partitions. Acquisition-level separation catches accidental reuse of a single
capture. Sample-level separation catches duplicated or copied records even when
patient metadata are incomplete.

This audit complements, rather than replaces, the device-held-out protocol and
external-validation contract.

## Provenance principle

Dataset transformations should preserve identity metadata. If an operation
removes or changes an identity field, that transformation must be documented
and the corresponding leakage audit repeated.

## Content-level duplicate guard

Identity checks compare IDs, not pixels. An image file whose exact bytes appear
under two different patients cannot be kept apart by a patient-level split.

- `split` hashes every image before splitting and refuses when any image is
  missing/unreadable or when identical content belongs to more than one patient
  (`cross_patient_duplicate_groups` in `src/smartbio/audit.py`). Duplicates
  within one patient are allowed: they stay in the same partition.
- `audit` reports `cross_patient_duplicate_groups` in `FINAL_DATA_AUDIT.json`
  (any exact duplicate already fails `exact_duplicate_free`).
- Resolve such images with an explicit, documented exclusion; never by silently
  dropping or reassigning rows.
