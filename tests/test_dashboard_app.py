"""Runs dashboard/app.py with Streamlit's test harness on a temporary artifact folder.

Skipped where the optional ``dashboard`` extra (streamlit, plotly) is not installed.
"""
import json
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("streamlit")
pytest.importorskip("plotly")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = Path(__file__).resolve().parents[1] / "dashboard" / "app.py"
PAGES = ["Command Center", "Dataset Explorer", "Image & ROI Studio",
         "Quality & Provenance", "Experiment Observatory", "Evidence & Reports"]


@pytest.fixture
def artifact_root(tmp_path, monkeypatch):
    (tmp_path / "data" / "canonical").mkdir(parents=True)
    (tmp_path / "outputs" / "demo" / "old").mkdir(parents=True)
    (tmp_path / "reports").mkdir()
    image = tmp_path / "img.png"
    from PIL import Image
    Image.new("RGB", (40, 30), (200, 120, 90)).save(image)
    pd.DataFrame({
        "patient_id": ["0001", "0002"], "image_id": ["01", "02"], "image_path": [str(image), str(image)],
        "biomarker": ["bilirubin", "bilirubin"], "target_value": [5.0, 7.0], "data_origin": ["synthetic"] * 2,
        "roi_x0": [2, 2], "roi_y0": [2, 2], "roi_x1": [20, 20], "roi_y1": [20, 20],
    }).to_csv(tmp_path / "data" / "canonical" / "synthetic.csv", index=False)
    (tmp_path / "outputs" / "demo" / "report.json").write_text(json.dumps(
        {"data_origin": "SYNTHETIC", "freeze_verified": True, "test_metrics": {"mae": 2.2}}), encoding="utf-8")
    (tmp_path / "outputs" / "demo" / "old" / "report.json").write_text(json.dumps(
        {"freeze_verified": True, "test_metrics": {"mae": 2.2}}), encoding="utf-8")
    (tmp_path / "reports" / "neojaundice_audit.json").write_text(json.dumps(
        {"usage_class": "development_only"}), encoding="utf-8")
    monkeypatch.setenv("SMARTBIO_DASHBOARD_ROOT", str(tmp_path))
    return tmp_path


def _run(page):
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    if page != PAGES[0]:
        at.sidebar.radio[0].set_value(page).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _texts(elements):
    return " ".join(str(e.value) for e in elements)


@pytest.mark.parametrize("page", PAGES)
def test_every_workspace_renders_without_exception(artifact_root, page):
    at = _run(page)
    assert "not a validated diagnostic device" in _texts(at.info)


def test_synthetic_dataset_is_labelled_synthetic(artifact_root):
    at = _run("Command Center")
    assert "data_origin: SYNTHETIC" in _texts(at.warning)


def test_unlabelled_report_is_never_shown_as_real(artifact_root):
    at = _run("Experiment Observatory")
    reports = at.selectbox[0].options
    assert sorted(r.replace("\\", "/") for r in reports) == [
        "outputs/demo/old/report.json", "outputs/demo/report.json"]
    old = next(r for r in reports if "old" in r)
    at.selectbox[0].set_value(old).run()
    assert "data_origin: NOT_RECORDED" in _texts(at.error)


def test_quality_page_shows_the_strict_gate(artifact_root):
    at = _run("Quality & Provenance")
    assert "assess_quantitative_eligibility" in _texts(at.markdown)
    assert "FAIL" in _texts(at.markdown)


def test_empty_root_shows_guidance(tmp_path, monkeypatch):
    monkeypatch.setenv("SMARTBIO_DASHBOARD_ROOT", str(tmp_path))
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert not at.exception
    assert "No local canonical datasets" in _texts(at.info)
