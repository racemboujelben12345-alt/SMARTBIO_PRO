# SMARTBIO PRO Research Workbench

Local, read-only viewer of the artifacts the SMARTBIO pipeline has already
written on this computer. It does not train models, compute performance,
modify raw datasets, write into the repository or upload images.

It complements the mobile application (`apps/mobile`), which does not display
pipeline results. It is a research tool, not a diagnostic device.

## Install

    python -m pip install -e ".[dashboard]"

## Launch from the repository root

    python -m streamlit run dashboard/app.py --server.address localhost --browser.gatherUsageStats false

`--server.address localhost` keeps the dashboard on this computer: without it,
Streamlit also listens on the local network, which would expose local patient
images to other machines. `--browser.gatherUsageStats false` turns off
Streamlit's usage telemetry.

## Workspaces

- Command Center: overview of a selected canonical dataset and the latest reports.
- Dataset Explorer: searchable and filterable CSVs, missingness, descriptive correlations, filtered export.
- Image & ROI Studio: local image browser with the ROI rectangle recorded in the table.
- Quality & Provenance: result of the project's strict quantitative gate
  (`smartbio.readiness.assess_quantitative_eligibility`, unchanged), an
  on-demand SHA-256 duplicate review, and audit report previews.
- Experiment Observatory: displays existing experiment report JSON; it generates no metric.
- Evidence & Reports: artifact inventory with each artifact's `data_origin`, preview and exportable manifest.

## Data origin

Every dataset and report is shown with its `data_origin` label:

| Label | Source | Shown as |
|---|---|---|
| `SYNTHETIC` | written by the pipeline from the rows | synthetic values, not performance results |
| `MIXED`, `UNKNOWN` | written by the pipeline from the rows (`smartbio.data_origin`) | origin not established |
| `NOT_RECORDED` | the JSON artifact carries no label (for example a report written before the label existed) | origin not recorded; never shown as real data |

The dashboard never infers an origin from a folder name.

## Discovery locations

- `data/canonical/*.csv`
- `outputs/**/*.csv` and `*.json`
- `reports/**/*.csv` and `*.json`

Set `SMARTBIO_DASHBOARD_ROOT` to read these folders under another root (used by the tests).

## Limits

- A canonical CSV is not quantitatively eligible unless the strict gate passes.
- In this version no real dataset passes that gate: no real-data performance exists (`docs/FINAL_REPORT.md`).
- The ROI rectangle is displayed as declared in the table; the dashboard does not validate it.
- The dashboard tests run in CI only for the helpers (`smartbio.dashboard_data`); the
  Streamlit page tests run where the `dashboard` extra is installed.
