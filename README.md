# SmartBio PRO

**Biophysics-aware, quality-gated, multi-device smartphone optical biomarker research platform**

Targets:
- Hemoglobin (Hb)
- Bilirubin

SmartBio is a research prototype for estimation/screening, not a clinical diagnostic device.

## Final status (2026-12-07)

The pipeline is validated as software, on **synthetic data only**. No real dataset available to the project passes the strict quantitative contract, so no real training or performance exists. See `docs/FINAL_REPORT.md` and the reproducible demo `python scripts/synthetic_e2e_demo.py --output outputs/demo/run1` (`docs/SYNTHETIC_E2E_DEMO.md`).

## Architecture

RAW
 ↓
Schema discovery
 ↓
Explicit mapping (never guessed)
 ↓
Canonical provenance-preserving dataset
 ↓
Integrity audit
 ├─ inventory
 ├─ exact duplicates
 ├─ image readability/dimensions
 ├─ missingness
 ├─ quality
 ├─ target sanity
 └─ patient leakage
 ↓
Patient-level / device-held-out splits
 ↓
Explicit anatomical ROI + optical/color features
 ↓
Biophysical guardrails
 ├─ sRGB linearization
 ├─ relative optical-density model (reference required)
 ├─ absorption + scattering forward model
 ├─ chromophore identifiability check
 └─ camera/acquisition physics audit
 ↓
Calibration (implemented: affine; other modes are experimental plans)
 ↓
ML + uncertainty (research layer)
 ↓
Regression/agreement evaluation
 ↓
Robustness report

## Installation

```bash
python -m pip install -e ".[dev]"
```

## First run

```bash
python -m smartbio.cli discover --metadata data/metadata/YOUR.csv
```

Then edit:
`configs/mapping.template.yaml`

Only after explicit mapping:

```bash
python -m smartbio.cli canonicalize \
  --metadata data/metadata/YOUR.csv \
  --mapping configs/mapping.template.yaml \
  --dataset YOUR_DATASET \
  --biomarker hemoglobin \
  --unit g/dL \
  --output data/canonical/hb.csv
```

Then:

```bash
python -m smartbio.cli audit \
  --metadata data/canonical/hb.csv \
  --output outputs/local/hb_audit_20261207
```

Only if the audit passes:

```bash
python -m smartbio.cli split \
  --metadata data/canonical/hb.csv \
  --output data/splits/hb

# Physics/acquisition audit before quantitative optical modeling
python -m smartbio.cli physics-audit \
  --metadata data/canonical/hb.csv \
  --output outputs/local/hb_physics_audit_20261207.json
```

## Local output path safety

All CLI commands that generate files or report directories validate their output paths before writing:

- A new output created **inside the repository** must be covered by a Git ignore rule.
- Existing files and directories are never overwritten. Use a new run-specific name for each report.
- Output paths outside the repository are also supported.
- The recommended local artifact root is `outputs/local/`; the repository already ignores the complete `outputs/` directory.
- Raw source images and source metadata remain inputs only. The CLI explicitly refuses output targets under `data/raw/`, even though that directory is Git-ignored.

Use repository-relative paths with forward slashes. The same examples work from Git Bash and Windows PowerShell when the current directory is the repository root:

```bash
python -m smartbio.cli neojaundice-audit \
  --csv data/raw/neojaundice/chd_jaundice_published_2.csv \
  --images data/raw/neojaundice/images \
  --output outputs/local/neojaundice_audit_run_01.json
```

For a rerun, choose a new name such as `neojaundice_audit_run_02.json`. The CLI deliberately refuses to overwrite an earlier report or canonical output.

## Biophysical rules

1. Smartphone RGB/JPEG values are camera-encoded signals, not calibrated spectral irradiance.
2. Tissue is modeled as an absorbing **and scattering** medium; a straight Beer-Lambert inversion is not accepted as an absolute tissue measurement.
3. Relative optical density requires a valid reference image and controlled geometry.
4. Flash/ambient correction uses a calibrated channel-wise gain; naive subtraction is not considered quantitative.
5. Auto white balance is rejected for quantitative color experiments.
6. RGB has at most three independent measurement channels; unconstrained inversion of four chromophores (e.g. HbO2, Hb, bilirubin, melanin) is underdetermined.
7. Spectral extinction coefficients must be supplied from an external traceable source; the repository does not invent biological constants.
8. Working distance, incidence angle, exposure, ISO and illumination state are treated as physical confounders.

## Scientific rules

1. No image-level random split.
2. No patient appears in multiple partitions.
3. Calibration must be fitted only on training/calibration data.
4. External datasets are not silently mixed into training.
5. Quality flags do not delete raw data.
6. Thresholds are engineering starting points, not clinical thresholds.
7. Hb and bilirubin are separate model branches.
8. Reference standards remain laboratory Hb and TSB.
9. Missing reference provenance must never default to laboratory status.
10. Survey/self-reported targets may be retained for ingestion and descriptive audit, but are not eligible for quantitative benchmarking under the current target provenance gate.

## PRO scientific safeguards

- Hb and bilirubin are independent target-specific branches.
- Hb ROI contracts: conjunctiva or nail-bed. Bilirubin ROI contracts: forehead, sternum, or abdomen.
- The code does not claim automatic anatomical localization; a validated detector is required before deployment.
- Flash/no-flash subtraction requires comparable device, exposure and ISO metadata; supplied white-balance/geometry metadata are also checked when present.
- A flash metadata field is not evidence that flash was active. Only recognized explicit flash states are mapped; unrecognized or absent states remain missing.
- Fingertip manifest adapters do not infer that a supplied target is a laboratory CBC, nor that the acquisition used flash. Reference method/type and illumination must be explicitly supplied.
- Saturated pixels are explicitly flagged rather than silently treated as valid optical measurements.
- Unseen-device validation is patient-safe: patients appearing on the held-out device are excluded from training.
- Calibration requires finite paired observations and is intended to be fitted only on training/calibration data.
- Evaluation should include agreement, subgroup/device robustness and uncertainty coverage, not correlation alone.

## Scientific status

SmartBio PRO is a research framework. Its biophysical layer is a guardrail/forward-model layer, not a substitute for calibrated spectroscopy, Monte Carlo light-transport inversion, laboratory reference measurements, or clinical validation. It is **not** a validated clinical diagnostic device and its engineering thresholds are not clinical decision thresholds.

## Cross-platform application (Android / iOS / Web)

The product interface is developed with Expo + React Native + TypeScript, with a Node.js API layer. It is separate from the Python research engine.

Requirements: Node.js 20.18+ and npm 10+.

```bash
npm install
npm run dev:api
# in a second terminal
npm run dev:mobile
```

See [README_MOBILE.md](README_MOBILE.md) and [apps/mobile/README.md](apps/mobile/README.md) for setup and implementation boundaries. Raw datasets and patient images remain local. The app is a non-diagnostic research prototype; no clinical performance or validation is claimed.
