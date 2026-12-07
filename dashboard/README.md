# SMARTBIO PRO Research Workbench

Local-first interactive evidence viewer. It does not train models, modify raw datasets, or upload local images.

## Install
    python -m pip install -e ".[dashboard]"

## Launch from repository root
    python -m streamlit run dashboard/app.py

## Workspaces
- Command Center: selected-dataset overview and latest report status.
- Dataset Explorer: searchable/filterable CSVs, missingness, numeric relationships and filtered export.
- Image & ROI Studio: local image browser with recorded ROI overlay.
- Quality & Provenance: metadata checks, local SHA-256 duplicate review and audit previews.
- Experiment Observatory: displays actual experiment JSON reports; no fabricated metrics.
- Evidence & Reports: artifact inventory, preview and exportable manifest.

## Discovery locations
- data/canonical/*.csv
- outputs/local/**/*.csv and *.json
- outputs/**/*.csv and *.json
- reports/local/**/*.csv and *.json

The dashboard does not write into data/raw and does not overwrite source artifacts. It only exports a user-requested CSV through the browser.

Missing evidence is labelled unavailable or not verified. A canonical CSV is not automatically quantitatively eligible. SMARTBIO PRO is not a clinically validated diagnostic device.
