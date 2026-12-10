# Yakimov 2024 Hemoglobin Dataset — Intake and Compatibility Audit (2026-12-08)

**Verdict: `DEVELOPMENT_ONLY`.** The Yakimov metadata adapter, dedicated local ingestion wrapper and CLI route are implemented and have been exercised against the local dataset. The ingestion output contains 250 canonical records and 1,500 ROI sidecar annotations. A patient-disjoint, exact-content-aware split was generated and independently checked against the source images. However, strict target-provenance, canonical ROI integration and quantitative acquisition requirements remain unmet. The dataset is not approved for quantitative training, benchmarking or validation.

No model was trained or evaluated. No provenance or acquisition gate was relaxed. Raw patient images and metadata remain local and git-ignored.

## 1. Source, citation and data-use status

| Item | Observed |
|---|---|
| Dataset title | Dataset of human skin and fingernails images for non-invasive haemoglobin level assessment |
| Publication | Scientific Data 11, 1070 (2024) |
| Article DOI | 10.1038/s41597-024-03895-9 |
| Article | https://www.nature.com/articles/s41597-024-03895-9 |
| Figshare record | https://springernature.figshare.com/articles/dataset/25867432/1 |
| Local archive | `data.zip` |
| Local extracted directory | `data/raw/yakimov_2024/` |
| Archive SHA-256 | `447127bd69fba9f6ba78056732343798bfed0c4360ea538e88880f867e3897dd` |
| Dataset licence | **CC0 1.0 Universal**, as displayed in the Figshare record (dataset version 1). The dataset is dedicated to the public domain to the extent permitted by law. Privacy, publicity, and other independent rights may still apply. |

The publication describes laboratory haemoglobin measurements using a certified haematology analyser. This is a paper-level description; it does not provide a per-row reference measurement identifier in the local CSV.

## 2. Local files and structural integrity

| Check | Result |
|---|---:|
| Metadata records | 250 |
| Unique `PATIENT_ID` values | 250 |
| Files with `.jpg` extension (actual image format: PNG) | 251 |
| Metadata patients without a matching image | 0 |
| Images without a metadata record | 1 |
| Total extracted files | 252 |
| Image dimensions | 800 × 600 |
| Image mode | RGB |

The additional image without a matching metadata record was retained. It was not silently assigned to a patient or deleted.

The metadata columns are:

- `PATIENT_ID`
- `MEASUREMENT_DATE`
- `HB_LEVEL_GperL`
- `NAIL_BOUNDING_BOXES`
- `SKIN_BOUNDING_BOXES`

Patient identifiers are read as strings to preserve leading zeros.

## 3. Target interpretation and unit conversion

The source field `HB_LEVEL_GperL` is interpreted as haemoglobin in g/L. The adapter converts it to g/dL using:

`target_value_g_per_dL = HB_LEVEL_GperL / 10`

For the 250 adapted records:

| Statistic | Hb (g/dL) |
|---|---:|
| Minimum | 4.4 |
| Median | 13.15 |
| Mean | 12.7592 |
| Maximum | 16.9 |

The conversion is a unit conversion, not a correction, normalization or clinical interpretation of the values.

The paper describes venous blood collection and CBC analysis in a certified laboratory, with the blood measurement performed 10–15 minutes after hand imaging. This is a protocol-level timing description; the local CSV does not provide a row-level reference measurement ID or an individual acquisition-to-reference time delta. The adapter does not convert this interval into an invented per-record value.

## 4. Adapter implementation

The adapter function `adapt_yakimov_metadata(frame, *, images_dir)` is implemented in `src/smartbio/dataset_adapters.py`. It is now connected to `ingest_yakimov_local(...)` in `src/smartbio/ingestion.py` and the `ingest-yakimov` CLI command in `src/smartbio/cli.py`.

It:

- requires `PATIENT_ID` and `HB_LEVEL_GperL`;
- rejects empty or unsafe patient identifiers and duplicate patient IDs;
- rejects missing, non-numeric, non-finite or non-positive Hb values;
- requires a corresponding `{patient_id}.jpg` image;
- preserves patient IDs as strings;
- maps the biomarker to `hemoglobin`;
- converts Hb from g/L to g/dL;
- assigns the source label `Yakimov_2024_HB`;
- leaves unavailable row-level provenance, ROI and acquisition fields unset.

The adapter does not invent image-to-reference identities, ROI coordinates, device settings or acquisition conditions.

### 4.1 Local ingestion workflow

The dedicated command was executed successfully against the local Yakimov source files:

```bash
PYTHONPATH=src python -m smartbio.cli ingest-yakimov \
  --metadata data/raw/yakimov_2024/metadata.csv \
  --images data/raw/yakimov_2024/photo \
  --output-dir outputs/local/yakimov_ingestion
```

Observed output:

| Check | Result |
|---|---:|
| Canonical records written | 250 |
| Unique patients | 250 |
| ROI sidecar annotations written | 1,500 |
| Reported status | `DEVELOPMENT_ONLY` |
| `quantitative_ready` | `false` |

The command writes `canonical.csv` and `roi_annotations.csv` as a staged output and refuses an existing output directory. The generated local outputs are under the ignored `outputs/` directory; they are not raw-data additions to the repository. This confirms execution of the ingestion workflow, not quantitative eligibility.

## 5. Provenance, ROI and acquisition findings

### 5.1 Target provenance

The source paper describes a laboratory reference method, but the local metadata does not contain a per-record `reference_measurement_id`.

- `reference_measurement_id`: missing for all 250 records.
- `target_time_delta_min`: missing for all 250 records.
- `reference_method`: populated from the paper-level description, not independently verified for each CSV row.
- `reference_type`: `laboratory` reflects the described method category; it does not establish row-level traceability.

The target-provenance validator fails. The missing reference identities must not be fabricated from `PATIENT_ID`, file names or row order.

### 5.2 ROI provenance

The source paper defines each entry in `NAIL_BOUNDING_BOXES` and `SKIN_BOUNDING_BOXES` as:

`[top, left, bottom, right]`

It specifies three boxes per patient, ordered as index, middle and ring finger. The paper also describes the image path convention as `photo/{PATIENT_ID}.jpg`, supporting the patient-to-image linkage used by the adapter. The nail and skin boxes are distinct anatomical regions; they must not be relabelled as the project's existing `nailbed` ROI without an explicit, reviewed mapping.

A separate ROI sidecar adapter, `adapt_yakimov_roi_annotations(...)`, now preserves the source annotations without forcing six boxes into the single-ROI canonical record schema. Local validation against the extracted dataset reported:

| Sidecar check | Result |
|---|---:|
| Canonical image records linked | 250 / 250 |
| ROI annotations | 1,500 |
| Unique ROI IDs | 1,500 |
| Annotations per image | 6 |
| Nail annotations | 750 |
| Skin annotations | 750 |
| Index-finger annotations | 500 |
| Middle-finger annotations | 500 |
| Ring-finger annotations | 500 |
| Out-of-bounds or malformed geometry errors | 0 |

The sidecar maps source coordinates to `(x0, y0, x1, y1)` and checks each rectangle against its corresponding image dimensions. This confirms source-coordinate interpretation and local geometric integrity for the inspected files.

**This does not mean strict canonical ROI validation passes.** The current canonical schema represents one ROI per record, while this source supplies six annotations per image. The sidecar is isolated from the canonical and quantitative pipelines; multi-ROI integration, feature semantics and any mapping to existing target-specific ROI labels remain unresolved.

### 5.3 Acquisition metadata

The following quantitative acquisition fields are unavailable in the adapted records:

- `device_model`
- `exposure_us`
- `iso`
- `white_balance_mode`
- `working_distance_mm`
- `incidence_angle_deg`
- `illumination`

The quantitative acquisition gate passed **0 of 250** records. Missing acquisition settings are not inferred from image appearance or publication-level descriptions.

### 5.4 Patient- and content-aware partitioning

The local canonical ingestion output was passed through the `content-split` CLI using seed 42 and requested fractions of 70% / 15% / 15%:

```bash
PYTHONPATH=src python -m smartbio.cli content-split \
  --metadata outputs/local/yakimov_ingestion/canonical.csv \
  --output outputs/local/yakimov_content_split \
  --seed 42
```

The resulting manifest reported:

| Partition | Images | Patients |
|---|---:|---:|
| Train | 175 | 175 |
| Validation | 37 | 37 |
| Test | 38 | 38 |
| **Total** | **250** | **250** |

Additional manifest checks: 250 unique image hashes, no patient overlap, no exact SHA-256 overlap, and all input rows retained. The split method was `connected_patient_and_exact_sha256_components`.

An independent post-export check reloaded each partition CSV, recomputed image inventories and SHA-256 hashes from the original local images, and passed `assert_no_content_overlap()`:

| Independent partition check | Result |
|---|---:|
| Train | 175 rows; 175 patients; 175 unique hashes |
| Validation | 37 rows; 37 patients; 37 unique hashes |
| Test | 38 rows; 38 patients; 38 unique hashes |
| Patient overlap | False |
| Exact SHA-256 overlap | False |
| Overall independent file check | **PASSED** |

The exported partition CSVs intentionally do not contain SHA-256 values; the independent check recomputed them from the original images. This verifies partition integrity only. It does not establish target provenance, acquisition completeness, model performance or clinical validity.

## 6. Validation results

| Validation | Result |
|---|---|
| Adapter on local metadata | 250 records adapted |
| Dedicated `ingest-yakimov` CLI execution | 250 canonical records and 1,500 ROI annotations written |
| Patient identity | 250 unique IDs |
| Corresponding image existence | 250 / 250 |
| Basic canonical validation | Valid, with 2 warnings |
| Target provenance validation | FAIL |
| Strict canonical validation with target and ROI provenance | FAIL |
| Quantitative acquisition gate | 0 / 250 passed |
| Ingestion and dataset-adapter tests | 64 passed (`tests/test_ingestion.py` and `tests/test_dataset_adapters.py`) |
| Ingestion and CLI tests | 12 passed (`tests/test_ingestion.py` and `tests/test_cli.py`) |
| Content-aware split manifest | 250 records retained; no patient or exact-hash overlap |
| Independent exported-split file check | PASSED; 175 / 37 / 38 records re-inventoried |
| Full Python test suite (2026-12-09 integration run) | 866 passed, 1 skipped, 3 warnings (231.16 seconds) |
| Latest full Python test suite | 879 passed, 1 skipped, 3 warnings (590.82 seconds) |
| Latest targeted CLI, adapter and ingestion tests | 82 passed (30.39 seconds) |

The two basic canonical warnings concern incomplete ROI coordinates and missing image dimensions in the canonical records. The separate ROI sidecar geometry check passed, but the stricter canonical validators remain unchanged.

The three warnings in the latest full test run are pandas `ChainedAssignmentError` warnings emitted by test code in `tests/test_covariate_baseline.py` (lines 237, 238 and 241); they did not cause test failures.

The acquisition gate reports seven distinct missing quantitative fields across the records. The target-provenance failure reflects missing row-level reference measurement identities and related provenance requirements.

## 7. Permitted and prohibited use

**Permitted at the current status:**

- adapter and schema integration tests;
- image-loading and file-integrity checks;
- exploratory, clearly labelled descriptive inspection;
- development of tooling that does not claim quantitative Hb performance.

**Not approved at the current status:**

- quantitative model training;
- benchmark scoring or comparative model claims;
- patient-level validation or external validation;
- claims of clinical accuracy or readiness.

## 8. Requirements before quantitative use

Reassessment requires source-backed evidence for:

1. Per-record linkage between each image/patient and its laboratory Hb reference measurement.
2. Reference measurement identifiers and, where available, acquisition-to-reference timing.
3. A reviewed design for representing six source ROIs per image in the project's data model and downstream feature pipeline, including explicit anatomical semantics. The source coordinate convention and local box geometry have been verified, but the current canonical schema supports only one ROI per record.
4. Required acquisition metadata, or a documented acquisition protocol that satisfies the project's unchanged quantitative contract.

## Verified items

- **Dataset licence:** CC0 1.0 Universal, as displayed in the Figshare record (version 1). The scientific article has a separate licence; cite the article and dataset independently.
- **Image and ROI structure:** 250 patient-linked images verified; all 1,500 source ROI boxes (750 nail, 750 skin) are structurally valid and within image bounds.
- **Local data integrity:** one additional image (`185.jpg`) has no corresponding metadata record and is excluded from adapter ingestion.

Any newly obtained information must be traceable to the source. Missing fields must not be imputed merely to make the dataset pass a gate.

## 9. Final decision

**`DEVELOPMENT_ONLY` — adapter implementation, dedicated local ingestion execution and patient/content-aware partition integrity checks are successful; quantitative eligibility is not established.**

The Yakimov adapter and dedicated ingestion workflow are implemented and exercised locally. Targeted ingestion/adapter tests pass, and the exported patient/content-aware partitions passed an independent file-level integrity check. These results establish software workflow and partition integrity only; they do not establish row-level laboratory reference traceability, complete acquisition provenance, quantitative Hb suitability or clinical performance.

The raw dataset remains in `data/raw/yakimov_2024/`, which is covered by the repository's `data/raw/*` ignore rule. Raw patient data must not be committed or pushed.

### References

- *Dataset of human skin and fingernails images for non-invasive haemoglobin level assessment*. Scientific Data 11, 1070 (2024). https://doi.org/10.1038/s41597-024-03895-9
- Figshare dataset record: https://springernature.figshare.com/articles/dataset/25867432/1
- SMARTBIO PRO protocol: `docs/target_provenance_protocol.md`
