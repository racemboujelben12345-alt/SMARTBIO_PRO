# Mendeley Neonatal Jaundice — File-Level Audit (2026-12-07)

**Verdict: `DEVELOPMENT_ONLY`.** The strict quantitative gate fails (`FAIL`).
File integrity passes. The published dataset contains **images only**: no TSB
or TcB value, no infant identifier, no acquisition metadata and no ROI geometry.
It cannot support any bilirubin estimation, training or evaluation in SMARTBIO PRO.

No model was trained or evaluated. No quality-gate threshold or contract was
changed. Raw files stay local and git-ignored.

## 1. Source, licence and citation

| Item | Observed (public Mendeley Data API record) |
|---|---|
| Title | Neonatal Jaundice Assessment: A Dataset of Forehead and Sternum Images for Bilirubin Estimation |
| DOI | 10.17632/yfsz6c36vc.1 (version 1, the only version) |
| Published | 2024-05-30 |
| Licence | **CC BY 4.0** (`http://creativecommons.org/licenses/by/4.0`) |
| Authors | Fatemeh Makhloughi, Ghasem Sadeghi Bajestani, Raheleh Faramarzi |
| Institutions | Imam Reza University; Mashhad University of Medical Sciences |
| Linked article | none in the record |
| Access | anonymous public download; no account, token or access agreement |

Citation (CC BY 4.0 requires attribution and a statement of changes; the files
were not changed):

> Makhloughi F., Sadeghi Bajestani G., Faramarzi R. (2024). *Neonatal Jaundice
> Assessment: A Dataset of Forehead and Sternum Images for Bilirubin
> Estimation* (Version 1). Mendeley Data. https://doi.org/10.17632/yfsz6c36vc.1

## 2. What the source declares (not verifiable from the files)

The record's description states the following. These are claims of the
source; the files contain nothing that confirms or contradicts them.

- 300 infants; forehead and sternum images; JPG, 640 × 480.
- Captured with "a digital microscope" connected to a smartphone by USB.
- TSB determined from blood samples; TcB measured with an MBJ20 meter
  (0–32 mg/dL).
- Images taken within 30 minutes of the TSB and TcB measurements.
- Ghaem Hospital, Mashhad, Iran, 2023-01-01 to 2023-05-30; ethics approval
  IR.MUMS.MEDICAL.REC.1400.271; written and verbal parental consent.

## 3. Reproduction

```bash
python scripts/mendeley_neonatal_download.py          # -> data/raw/Mendeley_NeonatalJaundice/ (git-ignored)
python -m smartbio.cli mendeley-neonatal-audit \
  --root data/raw/Mendeley_NeonatalJaundice \
  --output reports/mendeley_neonatal/audit_<date>.json  # git-ignored, never overwritten
```

The download script uses only the public API, checks the licence, verifies the
published SHA-256 and size of every file, refuses to overwrite a differing
file, and refuses a destination that Git would track. The API record and
folder names are kept in `_source/`.

Content fingerprint of the local copy (SHA-256 over sorted
`folder/file:sha256` lines): `8f532d4adc45a032fef68f791a3f83ed898af4ef82e0cca2bc913de6da39f010`.

## 4. Findings

### 4.1 Files and integrity

| Check | Result |
|---|---|
| Files in the published record | 478, all `.jpg` |
| Folders | `Forehead` 239, `Sternum` 239; the record's root folder is empty |
| Tabular or document files (CSV, XLSX, JSON, TXT, PDF…) | **0** in the record, 0 locally |
| Downloaded, SHA-256 and size verified | 478 / 478; 0 mismatched, 0 missing, 0 extra |
| Readable images | 478; 0 unreadable |
| Format, size, mode | JPEG 478; 640 × 480 for all 478; RGB 478 |
| EXIF | none in any file (no device, date or exposure) |
| Exact duplicates (SHA-256) | 0 groups, within or across folders |

Not checked: near-duplicates (perceptual similarity).

### 4.2 Identity

- File names are the integers 1–239 in each folder, contiguous, with the same
  names in both folders.
- **No infant identifier is published.** Nothing documents that `Forehead/n.jpg`
  and `Sternum/n.jpg` come from the same infant. Such a pairing would be an
  assumption, so it is not made.
- The record declares 300 infants; at most 239 images per site are published.
  The difference is unexplained.
- Consequence: a patient-disjoint split cannot be established.

### 4.3 References (TSB/TcB)

- **No TSB or TcB value is published**, and no unit, date, time or
  image-to-measurement delay per image.
- The description says TSB came from blood and TcB from an MBJ20 meter, within
  30 minutes. With no values, these statements cannot be used.

### 4.4 Anatomical sites and ROI

- The folder names `Forehead` and `Sternum` are sites the SMARTBIO bilirubin
  ROI contract allows (`forehead`, `sternum`, `abdomen`). The site label comes
  from the source folder name.
- No ROI geometry is published. The images are skin close-ups that fill the
  frame (visual inspection of two images); a full-frame ROI would be a project
  decision, not a source fact, so none is set.

### 4.5 Acquisition metadata

All seven strict-contract fields are absent: `device_model`, `exposure_us`,
`iso`, `white_balance_mode`, `working_distance_mm`, `incidence_angle_deg`,
`illumination`. The device is described only as "a digital microscope", a
different modality from smartphone-camera imaging.

### 4.6 Image quality (existing gate, unchanged, descriptive)

`QualityGateConfig` defaults (njn_v1 values: engineering choices, W6):

| Site | PASS / REVIEW / FAIL | Low sharpness | Low dynamic range | High saturation | Median sharpness | Median dynamic range | Median saturation ratio |
|---|---|---|---|---|---|---|---|
| Forehead | 0 / 0 / 239 | 239 | 238 | 187 | 225.7 (threshold 1454.4) | 129 (threshold 172) | 0.043 (threshold 0.011) |
| Sternum | 0 / 0 / 239 | 239 | 239 | 135 | 69.7 | 106 | 0.017 |

All 478 images fail the gate. The thresholds were set on another dataset and
not fitted on microscope images, so this says that the gate does not transfer
to this modality, not that the images are unusable. The gate was not relaxed.

### 4.7 Labels and outliers

There are no labels, so no label consistency or outlier analysis is possible.

## 5. Strict contract comparison

The audit puts the observed data, and nothing else, through the unchanged
`assess_quantitative_eligibility`.

| Contract group | Provided by the source |
|---|---|
| Identity: `patient_id`, `acquisition_id` | no, no (`image_id` from file path only) |
| Target: `target_value`, `target_unit`, `target_source`, `reference_method`, `reference_measurement_id`, `reference_type` | none |
| ROI: `roi_type` / geometry / image size | site from folder name / none / observed |
| Acquisition: 7 fields | none |

Gate status: **FAIL**. Errors: missing `patient_id`, `target_value`,
`target_unit`, `acquisition_id`; the 7 acquisition fields are missing on all
478 rows.

## 6. Verdict and consequences

- **`DEVELOPMENT_ONLY`.** Rule: `FAIL` if licence, file presence, SHA-256 or
  readability fails; `PASS` only if the unchanged strict gate passes;
  otherwise `DEVELOPMENT_ONLY`.
- Possible uses without a target: image-handling and ROI tooling tests, and
  descriptive quality-gate behaviour on another modality.
- Not usable for: any training, any bilirubin estimate, patient-level
  evaluation, or external validation of NeoJaundice.
- **What would unblock it:** the per-image TSB values (unit, timing), the TcB
  values kept separate, an infant identifier linking both sites, and the
  acquisition settings. These can only come from the authors (the record
  lists their ORCID identifiers). Nothing may be filled in from the
  description.
- The plan's assumption that this dataset was "the only bilirubin source with
  a documented reference" is therefore not confirmed at file level: the
  reference is documented in prose but its values are not published.
