"""SMARTBIO PRO Research Workbench: a local, read-only viewer of pipeline artifacts.

Launch from the repository root:
    python -m streamlit run dashboard/app.py --server.address localhost --browser.gatherUsageStats false

It displays existing files only. It trains nothing, computes no performance,
writes nothing into the repository and uploads nothing. Every artifact is shown
with the data_origin label the pipeline wrote; an artifact without one is shown
as "origin not recorded", never as real data.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from PIL import Image, ImageDraw

from smartbio.dashboard_data import (
    discover_files,
    exact_duplicate_groups,
    is_experiment_report,
    origin_notice,
    read_json,
    read_table,
    report_origin,
    report_status,
    status_class,
    strict_eligibility,
    table_origin,
)

# SMARTBIO_DASHBOARD_ROOT lets tests point the dashboard at a temporary folder.
ROOT = Path(os.environ.get("SMARTBIO_DASHBOARD_ROOT", Path(__file__).resolve().parents[1])).resolve()
DATA = ROOT / "data" / "canonical"
OUTPUTS = (ROOT / "outputs", ROOT / "reports")

st.set_page_config(page_title="SMARTBIO PRO | Research Workbench", page_icon="🧬",
                   layout="wide", initial_sidebar_state="expanded")
# System fonts only: the dashboard makes no network request.
st.markdown("""
<style>
:root{--ink:#eaf1f8;--muted:#93a4b8;--line:rgba(148,163,184,.17);--cyan:#57d5d0}
.stApp{background:radial-gradient(ellipse at 12% 0%,rgba(28,93,111,.24),transparent 34%),linear-gradient(135deg,#08111c,#0b1623 55%,#0d1b2a);color:var(--ink)}
[data-testid="stSidebar"]{background:#0b1724;border-right:1px solid var(--line)}
.block-container{padding-top:1.4rem;max-width:1600px}
h1,h2,h3{letter-spacing:-.035em}
h1{font-weight:800;font-size:2.35rem}
.eyebrow{font-size:.7rem;letter-spacing:.19em;text-transform:uppercase;color:var(--cyan);font-weight:700}
.hero{padding:1.45rem 1.7rem;border:1px solid rgba(87,213,208,.22);border-radius:22px;background:linear-gradient(115deg,rgba(22,48,65,.95),rgba(16,29,44,.82));margin-bottom:1.2rem}
.hero p{color:#a9bbcc;margin:0}
.metric{background:linear-gradient(145deg,#172a3b,#0f1c2b);border:1px solid var(--line);border-radius:17px;padding:17px 18px;min-height:112px}
.metric-label{color:#9fb0c1;font-size:.75rem;text-transform:uppercase;letter-spacing:.11em;font-weight:700}
.metric-value{font-size:1.8rem;font-weight:800;color:#f1f7fc;margin-top:8px}
.metric-note{font-size:.75rem;color:#8196aa;margin-top:2px}
.status{display:inline-block;padding:5px 10px;border-radius:999px;font-size:.72rem;font-weight:700;border:1px solid var(--line)}
.ok{color:#6ee7c1;background:rgba(16,185,129,.1)}.warn{color:#f7c873;background:rgba(245,158,11,.1)}.bad{color:#ff8d9c;background:rgba(244,63,94,.1)}
</style>""", unsafe_allow_html=True)

RESEARCH_NOTICE = (
    "Research prototype for experimental optical screening research, not a validated "
    "diagnostic device. In this version no real dataset passes the strict quantitative gate, "
    "so no real-data performance exists (docs/FINAL_REPORT.md). Counts and charts below "
    "describe files on this computer; they are not clinical or analytical results."
)


def label(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def image_file(value) -> Path:
    path = Path(str(value))
    return path if path.is_absolute() else ROOT / path


def metric(name, value, note):
    st.markdown(f'<div class="metric"><div class="metric-label">{name}</div>'
                f'<div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',
                unsafe_allow_html=True)


def badge(value) -> str:
    return f'<span class="status {status_class(value)}">{value}</span>'


def show_origin(origin: str) -> None:
    level, message = origin_notice(origin)
    (st.error if level == "error" else st.warning)(f"data_origin: {origin}. {message}")


@st.cache_data(show_spinner=False)
def cached_table(path: str, mtime: float) -> pd.DataFrame:
    return read_table(Path(path))


@st.cache_data(show_spinner=False)
def cached_json(path: str, mtime: float):
    return read_json(Path(path))


@st.cache_data(show_spinner=False)
def cached_eligibility(path: str, mtime: float) -> dict:
    return strict_eligibility(read_table(Path(path)))


@st.cache_data(show_spinner=False)
def cached_duplicates(path: str, mtime: float) -> pd.DataFrame:
    frame = read_table(Path(path))
    if "image_path" in frame:
        frame = frame.assign(image_path=frame["image_path"].map(lambda v: str(image_file(v))))
    return exact_duplicate_groups(frame)


def frame(path: Path) -> pd.DataFrame:
    return cached_table(str(path), path.stat().st_mtime)


def report(path: Path):
    return cached_json(str(path), path.stat().st_mtime)


canonical = discover_files((DATA,), (".csv",))
artifacts = discover_files(OUTPUTS, (".csv", ".json"))
jsons = [p for p in artifacts if p.suffix.lower() == ".json"]
csvs = list(dict.fromkeys(canonical + [p for p in artifacts if p.suffix.lower() == ".csv"]))

with st.sidebar:
    st.markdown('<div class="eyebrow">SMARTBIO / PRO</div><h2>Research Workbench</h2>', unsafe_allow_html=True)
    page = st.radio("WORKSPACES", ["Command Center", "Dataset Explorer", "Image & ROI Studio",
                                   "Quality & Provenance", "Experiment Observatory", "Evidence & Reports"])
    st.divider()
    st.caption("LOCAL-FIRST • READ-ONLY • NO DATA UPLOAD")
    st.caption(f"{len(canonical)} canonical CSV · {len(jsons)} JSON reports · {len(csvs) - len(canonical)} report CSVs")
    if st.button("↻ Refresh local artifacts", width="stretch"):
        st.cache_data.clear()
        st.rerun()

st.markdown('<div class="hero"><div class="eyebrow">Optical biomarker research workbench</div>'
            '<h1>SMARTBIO PRO</h1><p>Local viewer of traceable data, quality and experiment artifacts</p></div>',
            unsafe_allow_html=True)
st.info(RESEARCH_NOTICE)

if not csvs and not jsons:
    st.info("No local canonical datasets or report artifacts detected. Run a SMARTBIO CLI workflow, then refresh.")
    st.code("data/canonical/*.csv\noutputs/**/*.json|*.csv\nreports/**/*.json|*.csv")
    st.stop()

if page == "Command Center":
    st.markdown("### Operational overview")
    if canonical:
        names = [label(p) for p in canonical]
        chosen = st.selectbox("Canonical dataset", names)
        df = frame(next(p for p in canonical if label(p) == chosen))
        show_origin(table_origin(df))
        targets = pd.to_numeric(df["target_value"], errors="coerce") if "target_value" in df else pd.Series(dtype=float)
        cols = st.columns(4)
        with cols[0]: metric("Records", f"{len(df):,}", "Canonical rows")
        with cols[1]: metric("Patients", f"{df.patient_id.nunique():,}" if "patient_id" in df else "N/A", "Unique identities")
        with cols[2]: metric("Biomarkers", df.biomarker.nunique() if "biomarker" in df else "N/A", "Separate target branches")
        with cols[3]: metric("Target present", f"{targets.notna().mean() * 100:.1f}%" if len(targets) else "N/A",
                             "Non-missing values, provenance not implied")
        a, b = st.columns([1.2, 1])
        with a:
            st.markdown("#### Dataset composition")
            if "biomarker" in df:
                counts = df.biomarker.fillna("Missing").value_counts().rename_axis("Biomarker").reset_index(name="Records")
                st.plotly_chart(px.pie(counts, names="Biomarker", values="Records", hole=.65,
                                       color_discrete_sequence=["#57d5d0", "#77a9ff", "#d5a6ff"]), width="stretch")
        with b:
            st.markdown("#### Distribution of recorded target values")
            if len(targets.dropna()):
                st.plotly_chart(px.histogram(x=targets.dropna(), nbins=25, template="plotly_dark",
                                             color_discrete_sequence=["#57d5d0"]), width="stretch")
            else:
                st.info("No numeric target values available.")
    else:
        st.markdown("### Research pipeline")
        for n, t, d in [("01", "Raw data & provenance", "Source metadata and acquisition context"),
                        ("02", "Integrity & eligibility", "Duplicates, readability and target provenance"),
                        ("03", "Patient-safe partitions", "Identity and image-content leakage controls"),
                        ("04", "ROI & optical features", "Anatomy, image QC and optical preprocessing"),
                        ("05", "Frozen experiments", "Train, calibration and untouched test"),
                        ("06", "Evidence & reporting", "Reproducible metrics and audit trail")]:
            st.markdown(f'<div class="metric" style="margin:.45rem 0;min-height:70px"><div class="eyebrow">{n}</div>'
                        f'<b>{t}</b><div class="metric-note">{d}</div></div>', unsafe_allow_html=True)
    st.markdown("#### Latest reports")
    for p in jsons[:6]:
        obj = report(p)
        st.markdown(f"{label(p)} &nbsp; {badge(report_status(obj))} &nbsp; {badge('data_origin: ' + report_origin(obj))}",
                    unsafe_allow_html=True)

elif page == "Dataset Explorer":
    st.markdown("### Dataset Explorer")
    chosen = st.selectbox("Data artifact", [label(p) for p in csvs])
    path = next(p for p in csvs if label(p) == chosen)
    df = frame(path)
    show_origin(table_origin(df))
    if not df.empty:
        a, b, c = st.columns(3)
        with a: metric("Rows", f"{len(df):,}", "Selected artifact")
        with b: metric("Columns", len(df.columns), "Schema width")
        with c: metric("Missing cells", f"{int(df.isna().sum().sum()):,}", "Across all fields")
        query = st.text_input("Search records", placeholder="device, biomarker, patient…")
        view = df.copy()
        if query:
            view = view[view.astype("string").apply(lambda col: col.str.contains(query, case=False, na=False, regex=False)).any(axis=1)]
        fcols = st.columns(3)
        for i, col in enumerate(("biomarker", "target_source", "device_model")):
            if col in view:
                opts = sorted(view[col].dropna().astype(str).unique())
                with fcols[i]:
                    selected = st.multiselect("Filter " + col, opts, default=opts)
                view = view[view[col].astype(str).isin(selected)] if selected else view.iloc[0:0]
        st.caption(f"Showing {len(view):,} / {len(df):,} rows")
        st.dataframe(view, width="stretch", height=390, hide_index=True)
        miss = (df.isna().mean() * 100).sort_values(ascending=False).head(18).rename("Missing %").rename_axis("Field").reset_index()
        x, y = st.columns(2)
        with x:
            st.markdown("#### Missingness profile")
            st.plotly_chart(px.bar(miss.sort_values("Missing %"), x="Missing %", y="Field", orientation="h",
                                   template="plotly_dark", color_discrete_sequence=["#77a9ff"]), width="stretch")
        with y:
            st.markdown("#### Numeric correlations (descriptive only)")
            numeric = df.select_dtypes(include="number")
            if numeric.shape[1] > 1:
                st.plotly_chart(px.imshow(numeric.corr(), text_auto=".2f", aspect="auto",
                                          color_continuous_scale="Tealgrn", template="plotly_dark"), width="stretch")
            else:
                st.info("At least two numeric fields are required.")
        st.download_button("Export filtered view", view.to_csv(index=False).encode("utf-8"),
                           file_name=path.stem + "_filtered.csv", mime="text/csv")

elif page == "Image & ROI Studio":
    st.markdown("### Image & ROI Studio")
    if not canonical:
        st.info("A canonical CSV with local image_path values is required.")
    else:
        chosen = st.selectbox("Image dataset", [label(p) for p in canonical])
        df = frame(next(p for p in canonical if label(p) == chosen))
        show_origin(table_origin(df))
        if "image_path" not in df:
            st.warning("image_path is missing.")
        else:
            if "biomarker" in df:
                branch = st.selectbox("Biomarker", ["All"] + sorted(df.biomarker.dropna().astype(str).unique()))
                if branch != "All":
                    df = df[df.biomarker.astype(str) == branch]
            valid = df[df.image_path.map(lambda x: image_file(x).is_file())].reset_index(drop=True)
            st.caption(f"{len(valid)} readable local paths available")
            if not valid.empty:
                idx = st.selectbox("Select image", range(len(valid)),
                                   format_func=lambda i: f"{i + 1:04d} · {Path(str(valid.iloc[i].image_path)).name}")
                row = valid.iloc[idx]
                path = image_file(row.image_path)
                try:
                    im = Image.open(path).convert("RGB")
                    draw = ImageDraw.Draw(im)
                    coords = [row.get(k) for k in ("roi_x0", "roi_y0", "roi_x1", "roi_y1")]
                    if all(pd.notna(v) for v in coords):
                        x0, y0, x1, y1 = map(float, coords)
                        draw.rectangle((x0, y0, x1, y1), outline="#00e8d0", width=max(2, im.width // 300))
                    a, b = st.columns([1.3, 1])
                    with a:
                        st.image(im, width="stretch", caption=f"{path.name} · {im.width} × {im.height}")
                    with b:
                        st.markdown("#### Acquisition record")
                        for key in ("patient_id", "image_id", "biomarker", "roi_type", "roi_source", "target_value",
                                    "target_unit", "target_source", "reference_type", "device_model", "illumination",
                                    "quality_status", "calibration_status", "data_origin"):
                            if key in row and pd.notna(row[key]):
                                st.write(f"**{key.replace('_', ' ').title()}**  {row[key]}")
                        if all(pd.notna(v) for v in coords):
                            st.success("Recorded ROI rectangle overlaid (as declared in the table, not validated here).")
                        else:
                            st.warning("ROI coordinates are not fully recorded.")
                except Exception as exc:  # display only: a bad image must not stop the viewer
                    st.error(f"Image read failed: {exc}")
            else:
                st.warning("No matching local image files. Raw files are never uploaded.")

elif page == "Quality & Provenance":
    st.markdown("### Quality, identity & provenance")
    if canonical:
        chosen = st.selectbox("Canonical dataset", [label(p) for p in canonical])
        path = next(p for p in canonical if label(p) == chosen)
        df = frame(path)
        show_origin(table_origin(df))
        st.markdown("#### Strict quantitative gate (project rule, unchanged)")
        gate = cached_eligibility(str(path), path.stat().st_mtime)
        st.markdown(f"{badge(gate['status'])} &nbsp; {gate['rows_checked']:,} rows checked by "
                    "`smartbio.readiness.assess_quantitative_eligibility`", unsafe_allow_html=True)
        if gate["errors"]:
            with st.expander(f"{len(gate['errors'])} blocking reason(s)", expanded=True):
                for error in gate["errors"]:
                    st.markdown(f"- {error}")
        if gate["warnings"]:
            with st.expander(f"{len(gate['warnings'])} warning(s)"):
                for warning in gate["warnings"]:
                    st.markdown(f"- {warning}")
        st.caption("A canonical CSV is not quantitatively eligible unless this gate passes.")
        st.markdown("#### Exact-content duplicate review")
        if st.button("Compute SHA-256 of local images (reads every file)"):
            dup = cached_duplicates(str(path), path.stat().st_mtime)
            a, b = st.columns(2)
            with a: metric("Duplicate groups", len(dup), "Exact SHA-256 matches")
            with b: metric("Cross-patient groups", int((dup.patients > 1).sum()) if len(dup) else 0,
                           "Potential split contamination")
            if len(dup):
                st.dataframe(dup, width="stretch", hide_index=True)
    st.markdown("#### Audit report artifacts")
    for p in jsons:
        if any(x in p.name.lower() for x in ("audit", "freeze", "quality", "provenance", "neojaundice", "mendeley")):
            obj = report(p)
            with st.expander(f"{label(p)} · data_origin: {report_origin(obj)}"):
                show_origin(report_origin(obj))
                st.json(obj)

elif page == "Experiment Observatory":
    st.markdown("### Experiment Observatory")
    candidates = [(p, obj) for p in jsons if is_experiment_report(obj := report(p))]
    if not candidates:
        st.info("No experiment report JSON detected. The dashboard generates no illustrative metric.")
    else:
        chosen = st.selectbox("Experiment report", [label(p) for p, _ in candidates])
        p, obj = next(x for x in candidates if label(x[0]) == chosen)
        st.caption("Local artifact: " + label(p))
        show_origin(report_origin(obj))
        if isinstance(obj, dict) and "freeze_verified" in obj:
            st.markdown(f"freeze_verified: {badge(str(obj['freeze_verified']))}", unsafe_allow_html=True)
        st.warning("Read any metric only with the report's biomarker, unit, split protocol, frozen test, "
                   "eligibility status and data_origin. Software output is not clinical validation.")
        st.json(obj)

elif page == "Evidence & Reports":
    st.markdown("### Evidence & Reports")
    if artifacts:
        inventory = pd.DataFrame([{
            "Artifact": label(p),
            "Format": p.suffix.upper().lstrip("."),
            "data_origin": report_origin(report(p)) if p.suffix.lower() == ".json" else table_origin(frame(p)),
            "Modified": pd.Timestamp(p.stat().st_mtime, unit="s").strftime("%Y-%m-%d %H:%M"),
            "Size (bytes)": p.stat().st_size,
        } for p in artifacts])
        st.dataframe(inventory, width="stretch", hide_index=True)
        chosen = st.selectbox("Preview artifact", [label(p) for p in artifacts])
        p = next(p for p in artifacts if label(p) == chosen)
        if p.suffix.lower() == ".json":
            obj = report(p)
            show_origin(report_origin(obj))
            st.json(obj)
        else:
            df = frame(p)
            show_origin(table_origin(df))
            st.dataframe(df.head(100), width="stretch", hide_index=True)
        st.download_button("Export artifact manifest", inventory.to_csv(index=False).encode("utf-8"),
                           "smartbio_artifact_manifest.csv", "text/csv")
    st.warning("Research prototype only: software tests and pipeline completion do not establish "
               "clinical accuracy or clinical validation.")
