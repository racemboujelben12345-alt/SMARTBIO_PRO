# SmartBio PRO

**Biophysics-aware, quality-gated, multi-device smartphone optical biomarker research platform**

Targets:
- Hemoglobin (Hb)
- Bilirubin

SmartBio is a research prototype for estimation/screening, not a clinical diagnostic device.

## Status (2026-12-09, `main` at `1f95709`)

The pipeline is validated as software, on **synthetic data only**. No real dataset available to the project passes the strict quantitative contract, so no real training or performance exists. Real-data validation is blocked by two separate things: no admissible data, and open scientific decisions (D1–D8, N1–N4) in the pre-registered analysis plan, which is still `BROUILLON — NON GELÉ` (`docs/PREREGISTERED_ANALYSIS_PLAN_V1.md`). See `docs/FINAL_REPORT.md` and the reproducible demo `python scripts/synthetic_e2e_demo.py --output outputs/demo/run1` (`docs/SYNTHETIC_E2E_DEMO.md`).

| Status | What |
|---|---|
| Integrated in the frozen experiment, exercised end to end on synthetic data | ingestion, strict contracts, quality gate and features, patient- and content-disjoint splits, freeze and freeze audit, models, patient-level metrics and intervals, split-conformal calibration, covariate-only / intercept-only baseline, `data_origin` labels |
| Partial | SEWA and Fingertip adapters (fixtures only, no local data), ROI (no inter-annotator agreement), mobile app and API (no pipeline results displayed), local Research Dashboard (read-only viewer, merged in PR #95) |
| Implemented and unit-tested, **not** called by the pipeline | affine calibration, calibration transfer, external validation, device-held-out robustness, nested model selection, subgroup / temporal / perturbation / repeatability analyses, agreement and method-comparison diagnostics, uncertainty-calibration diagnostics |
| Not started | adaptive calibration |

Tests for the code of `main` `1f95709`, in two distinct environments:
- Local (Windows, Python 3.12, with the optional `dashboard` extra installed): 780 passed, 0 failed, 0 skipped, 0 errors. Run on commit `4879cb9`, whose tree is identical to `main` `1f95709`; not re-run on `main` itself.
- CI ("SmartBio CI", 6/6 jobs, `.[dev]` only, without the `dashboard` extra): 770 passed, 1 skipped (the Streamlit page test module, skipped as a whole).

19 CLI commands. Details and evidence: `docs/FINAL_REPORT.md` §1–§2.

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
Patient-level and image-content-disjoint splits
(device-held-out evaluation: module only, not wired into the experiment)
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
Calibration (affine: implemented and unit-tested, not wired into the
frozen experiment, which runs with calibration_id = "none"; adaptive: not started)
 ↓
ML + patient-level split-conformal uncertainty (integrated)
 ↓
Regression evaluation and covariate-only baseline comparison (integrated)
 ↓
Agreement and robustness analyses (modules unit-tested, not wired)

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
- Unseen-device validation is patient-safe: patients appearing on the held-out device are excluded from training (`device_robustness.py`, not yet wired into the frozen experiment).
- Calibration requires finite paired observations and is intended to be fitted only on training/calibration data.
- Evaluation should include agreement, subgroup/device robustness and uncertainty coverage, not correlation alone.

## Scientific status

SmartBio PRO is a research framework. Its biophysical layer is a guardrail/forward-model layer, not a substitute for calibrated spectroscopy, Monte Carlo light-transport inversion, laboratory reference measurements, or clinical validation. It is **not** a validated clinical diagnostic device and its engineering thresholds are not clinical decision thresholds.

## Cross-platform application (Android / iOS / Web)

The product interface is developed with Expo + React Native + TypeScript, with a Node.js API layer. It is separate from the Python research engine.

Requirements: Node.js 20.19+ and pnpm 12.27.0. The exact pnpm release is pinned in the root `package.json`.

Install pnpm once (npm is used only to bootstrap the pinned package manager), then install the frozen workspace:

```bash
npm install --global pnpm@12.27.0
pnpm install --frozen-lockfile
pnpm run dev:api
# in a second terminal
pnpm run dev:mobile
```

See [README_MOBILE.md](README_MOBILE.md) and [apps/mobile/README.md](apps/mobile/README.md) for setup and implementation boundaries. Raw datasets and patient images remain local. The app is a non-diagnostic research prototype; no clinical performance or validation is claimed. The app does not display pipeline results.

## Local Research Dashboard (optional)

A local, read-only Streamlit viewer of the artifacts the pipeline has already written (`data/canonical/`, `outputs/`, `reports/`). It shows each table's and report's `data_origin` label (an unlabelled report is shown as "origin not recorded", never as real data) and the result of the strict quantitative gate. It trains nothing, computes no performance and uploads nothing.

```bash
python -m pip install -e ".[dashboard]"
python -m streamlit run dashboard/app.py --server.address localhost --browser.gatherUsageStats false
```

`--server.address localhost` keeps local patient images off the network. See [dashboard/README.md](dashboard/README.md) and `docs/FINAL_REPORT.md` §6.1.
