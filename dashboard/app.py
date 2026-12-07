from __future__ import annotations
import hashlib, json
from pathlib import Path
from typing import Any
import pandas as pd
import plotly.express as px
import streamlit as st
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"/"canonical"
OUTPUTS=(ROOT/"outputs"/"local",ROOT/"outputs",ROOT/"reports"/"local")
st.set_page_config(page_title="SMARTBIO PRO | Research Workbench",page_icon="🧬",layout="wide",initial_sidebar_state="expanded")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root{--ink:#eaf1f8;--muted:#93a4b8;--line:rgba(148,163,184,.17);--cyan:#57d5d0}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:radial-gradient(ellipse at 12% 0%,rgba(28,93,111,.24),transparent 34%),linear-gradient(135deg,#08111c,#0b1623 55%,#0d1b2a);color:var(--ink)}
[data-testid="stSidebar"]{background:#0b1724;border-right:1px solid var(--line)}
.block-container{padding-top:1.4rem;max-width:1600px}
h1,h2,h3{font-family:'Manrope',sans-serif;letter-spacing:-.035em}
h1{font-weight:800;font-size:2.35rem}
.eyebrow{font-size:.7rem;letter-spacing:.19em;text-transform:uppercase;color:var(--cyan);font-weight:700}
.hero{padding:1.45rem 1.7rem;border:1px solid rgba(87,213,208,.22);border-radius:22px;background:linear-gradient(115deg,rgba(22,48,65,.95),rgba(16,29,44,.82));margin-bottom:1.2rem}
.hero p{color:#a9bbcc;margin:0}
.metric{background:linear-gradient(145deg,#172a3b,#0f1c2b);border:1px solid var(--line);border-radius:17px;padding:17px 18px;min-height:112px}
.metric-label{color:#9fb0c1;font-size:.75rem;text-transform:uppercase;letter-spacing:.11em;font-weight:700}
.metric-value{font-family:'Manrope';font-size:1.8rem;font-weight:800;color:#f1f7fc;margin-top:8px}
.metric-note{font-size:.75rem;color:#8196aa;margin-top:2px}
.status{display:inline-block;padding:5px 10px;border-radius:999px;font-size:.72rem;font-weight:700;border:1px solid var(--line)}
.ok{color:#6ee7c1;background:rgba(16,185,129,.1)}.warn{color:#f7c873;background:rgba(245,158,11,.1)}.bad{color:#ff8d9c;background:rgba(244,63,94,.1)}
</style>""",unsafe_allow_html=True)

def files_in(roots,suffixes):
    found=set()
    for root in roots:
        if root.exists():
            for suffix in suffixes: found.update(p for p in root.rglob("*"+suffix) if p.is_file())
    return sorted(found,key=lambda p:p.stat().st_mtime,reverse=True)
def csv_read(path):
    return pd.read_csv(path,dtype={c:"string" for c in ("patient_id","image_id","acquisition_id","reference_measurement_id")})
def json_read(path):
    try: return json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError): return None
def label(path):
    try: return str(path.relative_to(ROOT))
    except ValueError: return str(path)
def metric(name,value,note):
    st.markdown(f'<div class="metric"><div class="metric-label">{name}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',unsafe_allow_html=True)
def status(value):
    v=str(value).lower()
    cls="ok" if any(x in v for x in ("pass","success","complete","eligible")) else "bad" if any(x in v for x in ("fail","error","blocked")) else "warn"
    return f'<span class="status {cls}">{value}</span>'

canonical=files_in((DATA,),(".csv",))
artifacts=files_in(OUTPUTS,(".csv",".json"))
jsons=[p for p in artifacts if p.suffix.lower()==".json"]
csvs=list(dict.fromkeys(canonical+[p for p in artifacts if p.suffix.lower()==".csv"]))
with st.sidebar:
    st.markdown('<div class="eyebrow">SMARTBIO / PRO</div><h2>Research Workbench</h2>',unsafe_allow_html=True)
    page=st.radio("WORKSPACES",["Command Center","Dataset Explorer","Image & ROI Studio","Quality & Provenance","Experiment Observatory","Evidence & Reports"])
    st.divider()
    st.caption("LOCAL-FIRST • NO DATA UPLOAD")
    st.caption(f"{len(canonical)} canonical CSV · {len(jsons)} JSON reports · {len(csvs)-len(canonical)} report CSVs")
    if st.button("↻ Refresh local artifacts",use_container_width=True):
        st.cache_data.clear();st.rerun()
st.markdown('<div class="hero"><div class="eyebrow">Biomedical optical biomarker research platform</div><h1>SMARTBIO PRO</h1><p>Traceable data · quality-gated optical analysis · reproducible experiments</p></div>',unsafe_allow_html=True)
@st.cache_data(show_spinner=False)
def cached_csv(path,mtime): return csv_read(Path(path))
@st.cache_data(show_spinner=False)
def cached_json(path,mtime): return json_read(Path(path))
def frame(path): return cached_csv(str(path),path.stat().st_mtime)
def report(path): return cached_json(str(path),path.stat().st_mtime)

if not csvs and not jsons:
    st.info("Dashboard is ready. No local canonical datasets or report artifacts detected. Run a SMARTBIO CLI workflow, then refresh.")
    st.code("data/canonical/*.csv\noutputs/local/*.json\noutputs/local/*.csv")
    st.stop()

if page=="Command Center":
    st.markdown("### Operational overview")
    if canonical:
        names=[label(p) for p in canonical]; chosen=st.selectbox("Canonical dataset",names); df=frame(next(p for p in canonical if label(p)==chosen))
        targets=pd.to_numeric(df["target_value"],errors="coerce") if "target_value" in df else pd.Series(dtype=float)
        cols=st.columns(4)
        with cols[0]: metric("Records",f"{len(df):,}","Canonical rows")
        with cols[1]: metric("Patients",f"{df.patient_id.nunique():,}" if "patient_id" in df else "N/A","Unique identities")
        with cols[2]: metric("Biomarkers",df.biomarker.nunique() if "biomarker" in df else "N/A","Independent target branches")
        with cols[3]: metric("Target coverage",f"{targets.notna().mean()*100:.1f}%" if len(targets) else "N/A","Non-missing target values")
        a,b=st.columns([1.2,1])
        with a:
            st.markdown("#### Dataset composition")
            if "biomarker" in df:
                counts=df.biomarker.fillna("Missing").value_counts().rename_axis("Biomarker").reset_index(name="Records")
                st.plotly_chart(px.pie(counts,names="Biomarker",values="Records",hole=.65,color_discrete_sequence=["#57d5d0","#77a9ff","#d5a6ff"]),use_container_width=True)
        with b:
            st.markdown("#### Target distribution")
            if len(targets.dropna()): st.plotly_chart(px.histogram(x=targets.dropna(),nbins=25,template="plotly_dark",color_discrete_sequence=["#57d5d0"]),use_container_width=True)
            else: st.info("No numeric target values available.")
    else:
        st.markdown("### Research pipeline")
        for n,t,d in [("01","Raw data & provenance","Source metadata and acquisition context"),("02","Integrity & eligibility","Duplicates, readability and target provenance"),("03","Patient-safe partitions","Identity and image-content leakage controls"),("04","ROI & optical features","Anatomy, image QC and optical preprocessing"),("05","Frozen experiments","Train, calibration and untouched test"),("06","Evidence & reporting","Reproducible metrics and audit trail")]:
            st.markdown(f'<div class="metric" style="margin:.45rem 0;min-height:70px"><div class="eyebrow">{n}</div><b>{t}</b><div class="metric-note">{d}</div></div>',unsafe_allow_html=True)
    st.markdown("#### Latest reports")
    for p in jsons[:6]:
        obj=report(p); val=obj.get("status",obj.get("usage_class","Report available")) if isinstance(obj,dict) else "JSON artifact"
        st.markdown(f"{p.name} &nbsp; {status(val)}",unsafe_allow_html=True)

elif page=="Dataset Explorer":
    st.markdown("### Dataset Explorer")
    chosen=st.selectbox("Data artifact",[label(p) for p in csvs]); path=next(p for p in csvs if label(p)==chosen); df=frame(path)
    if not df.empty:
        a,b,c=st.columns(3)
        with a: metric("Rows",f"{len(df):,}","Selected artifact")
        with b: metric("Columns",len(df.columns),"Schema width")
        with c: metric("Missing cells",f"{int(df.isna().sum().sum()):,}","Across all fields")
        query=st.text_input("Search records",placeholder="device, biomarker, patient…")
        view=df.copy()
        if query: view=view[view.astype("string").apply(lambda col:col.str.contains(query,case=False,na=False)).any(axis=1)]
        fcols=st.columns(3)
        for i,col in enumerate(("biomarker","target_source","device_model")):
            if col in view:
                opts=sorted(view[col].dropna().astype(str).unique())
                with fcols[i]: selected=st.multiselect("Filter "+col,opts,default=opts)
                view=view[view[col].astype(str).isin(selected)] if selected else view.iloc[0:0]
        st.caption(f"Showing {len(view):,} / {len(df):,} rows")
        st.dataframe(view,use_container_width=True,height=390,hide_index=True)
        miss=(df.isna().mean()*100).sort_values(ascending=False).head(18).rename("Missing %").reset_index(names="Field")
        x,y=st.columns(2)
        with x:
            st.markdown("#### Missingness profile")
            st.plotly_chart(px.bar(miss.sort_values("Missing %"),x="Missing %",y="Field",orientation="h",template="plotly_dark",color_discrete_sequence=["#77a9ff"]),use_container_width=True)
        with y:
            st.markdown("#### Numeric relationships")
            numeric=df.select_dtypes(include="number")
            if numeric.shape[1]>1: st.plotly_chart(px.imshow(numeric.corr(),text_auto=".2f",aspect="auto",color_continuous_scale="Tealgrn",template="plotly_dark"),use_container_width=True)
            else: st.info("At least two numeric fields are required.")
        st.download_button("Export filtered view",view.to_csv(index=False).encode("utf-8"),file_name=path.stem+"_filtered.csv",mime="text/csv")

elif page=="Image & ROI Studio":
    st.markdown("### Image & ROI Studio")
    if not canonical: st.info("A canonical CSV with local image_path values is required.")
    else:
        chosen=st.selectbox("Image dataset",[label(p) for p in canonical]); df=frame(next(p for p in canonical if label(p)==chosen))
        if "image_path" not in df: st.warning("image_path is missing.")
        else:
            if "biomarker" in df:
                branch=st.selectbox("Biomarker",["All"]+sorted(df.biomarker.dropna().astype(str).unique()))
                if branch!="All": df=df[df.biomarker.astype(str)==branch]
            valid=df[df.image_path.map(lambda x:Path(str(x)).is_file())].reset_index(drop=True)
            st.caption(f"{len(valid)} readable local paths available")
            if not valid.empty:
                idx=st.selectbox("Select image",range(len(valid)),format_func=lambda i:f"{i+1:04d} · {Path(str(valid.iloc[i].image_path)).name}")
                row=valid.iloc[idx]; path=Path(str(row.image_path))
                try:
                    im=Image.open(path).convert("RGB"); draw=ImageDraw.Draw(im)
                    coords=[row.get(k) for k in ("roi_x0","roi_y0","roi_x1","roi_y1")]
                    if all(pd.notna(v) for v in coords):
                        x0,y0,x1,y1=map(float,coords); draw.rectangle((x0,y0,x1,y1),outline="#00e8d0",width=max(2,im.width//300))
                    a,b=st.columns([1.3,1])
                    with a: st.image(im,use_container_width=True,caption=f"{path.name} · {im.width} × {im.height}")
                    with b:
                        st.markdown("#### Acquisition record")
                        for key in ("patient_id","image_id","biomarker","roi_type","target_value","target_unit","device_model","illumination","quality_status","calibration_status"):
                            if key in row and pd.notna(row[key]): st.write(f"**{key.replace('_',' ').title()}**  {row[key]}")
                        if all(pd.notna(v) for v in coords): st.success("Recorded ROI rectangle overlaid.")
                        else: st.warning("ROI coordinates are not fully recorded.")
                except Exception as exc: st.error(f"Image read failed: {exc}")
            else: st.warning("No matching local image files. Raw files are never uploaded.")

elif page=="Quality & Provenance":
    st.markdown("### Quality, identity & provenance")
    if canonical:
        chosen=st.selectbox("Canonical dataset", [label(p) for p in canonical]); df=frame(next(p for p in canonical if label(p)==chosen))
        checks=[
          ("Patient identifiers present","patient_id" in df and df.patient_id.notna().all()),
          ("Image paths present","image_path" in df and df.image_path.notna().all()),
          ("Image files exist","image_path" in df and df.image_path.map(lambda x:Path(str(x)).is_file()).all()),
          ("Target provenance declared","target_source" in df and df.target_source.notna().all()),
          ("ROI geometry declared",all(k in df for k in ("roi_x0","roi_y0","roi_x1","roi_y1")) and df[["roi_x0","roi_y0","roi_x1","roi_y1"]].notna().all(axis=1).all())]
        for name,ok in checks: st.markdown(f"{status('PASS' if ok else 'NOT VERIFIED')} &nbsp; {name}",unsafe_allow_html=True)
        st.markdown("#### Exact-content duplicate review")
        if "image_path" in df and "patient_id" in df:
            hashes=[]
            for _,row in df[["image_path","patient_id"]].iterrows():
                fp=Path(str(row.image_path))
                if fp.is_file():
                    try:
                        h=hashlib.sha256(fp.read_bytes()).hexdigest(); hashes.append((h,str(row.patient_id)))
                    except OSError: pass
            if hashes:
                dup=pd.DataFrame(hashes,columns=["SHA-256","Patient"]).groupby("SHA-256").agg(images=("Patient","size"),patients=("Patient","nunique")).reset_index()
                dup=dup[dup.images>1]
                a,b=st.columns(2)
                with a: metric("Duplicate groups",len(dup),"Exact SHA-256 matches")
                with b: metric("Cross-patient groups",int((dup.patients>1).sum()),"Potential split contamination")
                if len(dup): st.dataframe(dup,use_container_width=True,hide_index=True)
    st.markdown("#### Audit report artifacts")
    for p in jsons:
        if any(x in p.name.lower() for x in ("audit","freeze","quality","provenance","neojaundice")):
            with st.expander(p.name): st.json(report(p))

elif page=="Experiment Observatory":
    st.markdown("### Experiment Observatory")
    candidates=[]
    for p in jsons:
        obj=report(p)
        if isinstance(obj,dict) and any(k in obj for k in ("metrics","results","freeze_verified","test_metrics","evaluation")): candidates.append((p,obj))
    if not candidates:
        st.info("No experiment result JSON detected. No illustrative metrics are generated. Place a real experiment report under outputs/local after a valid frozen run.")
    else:
        chosen=st.selectbox("Experiment report",[label(p) for p,_ in candidates]); p,obj=next(x for x in candidates if label(x[0])==chosen)
        st.caption("Actual local artifact: "+label(p)); st.json(obj)
        st.warning("Interpret metrics only with the report's biomarker, unit, split protocol, frozen test and eligibility status.")

elif page=="Evidence & Reports":
    st.markdown("### Evidence & Reports")
    if artifacts:
        inventory=pd.DataFrame([{"Artifact":label(p),"Format":p.suffix.upper().lstrip("."),"Modified":pd.Timestamp(p.stat().st_mtime,unit="s").strftime("%Y-%m-%d %H:%M"),"Size (bytes)":p.stat().st_size} for p in artifacts])
        st.dataframe(inventory,use_container_width=True,hide_index=True)
        chosen=st.selectbox("Preview artifact",[label(p) for p in artifacts]); p=next(p for p in artifacts if label(p)==chosen)
        if p.suffix.lower()==".json": st.json(report(p))
        else: st.dataframe(frame(p).head(100),use_container_width=True,hide_index=True)
        st.download_button("Export artifact manifest",inventory.to_csv(index=False).encode("utf-8"),"smartbio_artifact_manifest.csv","text/csv")
    st.warning("Research prototype only: software tests and pipeline completion do not establish clinical accuracy or clinical validation.")
