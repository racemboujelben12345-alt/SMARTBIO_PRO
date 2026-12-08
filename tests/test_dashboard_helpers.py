import json
import os
import time

import pandas as pd

from smartbio.dashboard_data import (
    NOT_RECORDED,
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
from smartbio.readiness import assess_quantitative_eligibility


# Original tests of the dashboard branch (PR #81), kept unchanged.

def test_dashboard_report_json_round_trip(tmp_path):
    path=tmp_path/"report.json"
    expected={"status":"PASS","rows":12,"freeze_verified":True}
    path.write_text(json.dumps(expected),encoding="utf-8")
    assert json.loads(path.read_text(encoding="utf-8"))==expected

def test_dashboard_csv_identity_loading_contract(tmp_path):
    path=tmp_path/"canonical.csv"
    pd.DataFrame({"patient_id":["0007","0012"],"image_id":["01","02"]}).to_csv(path,index=False)
    loaded=pd.read_csv(path,dtype={"patient_id":"string","image_id":"string"})
    assert loaded.patient_id.tolist()==["0007","0012"]
    assert loaded.image_id.tolist()==["01","02"]


# Helpers used by dashboard/app.py.

def test_read_table_keeps_identity_strings(tmp_path):
    path = tmp_path / "canonical.csv"
    pd.DataFrame({"patient_id": ["0007"], "image_id": ["01"], "target_value": [3.5]}).to_csv(path, index=False)
    loaded = read_table(path)
    assert loaded.patient_id.tolist() == ["0007"]
    assert loaded.image_id.tolist() == ["01"]
    assert loaded.target_value.tolist() == [3.5]


def test_read_json_returns_none_on_unreadable_file(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert read_json(bad) is None
    assert read_json(tmp_path / "missing.json") is None


def test_discover_files_filters_suffixes_ignores_missing_roots_and_deduplicates(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "sub").mkdir()
    old = tmp_path / "a" / "old.json"
    new = tmp_path / "a" / "sub" / "new.CSV"
    old.write_text("{}", encoding="utf-8")
    new.write_text("x\n1\n", encoding="utf-8")
    (tmp_path / "a" / "ignored.txt").write_text("x", encoding="utf-8")
    past = time.time() - 100
    os.utime(old, (past, past))
    found = discover_files([tmp_path / "a", tmp_path / "a", tmp_path / "absent"], [".json", ".csv"])
    assert found == [new.resolve(), old.resolve()]


def test_report_origin_reads_the_label_and_never_infers_one():
    assert report_origin({"data_origin": "SYNTHETIC"}) == "SYNTHETIC"
    assert report_origin({"data_origin": " synthetic "}) == "SYNTHETIC"
    # No label, empty label, wrong type or not a mapping: origin not recorded.
    assert report_origin({"test_metrics": {"mae": 1.0}}) == NOT_RECORDED
    assert report_origin({"data_origin": ""}) == NOT_RECORDED
    assert report_origin({"data_origin": None}) == NOT_RECORDED
    assert report_origin([1, 2]) == NOT_RECORDED
    assert report_origin(None) == NOT_RECORDED


def test_table_origin_uses_the_pipeline_rule():
    assert table_origin(pd.DataFrame({"data_origin": ["synthetic", "synthetic"]})) == "SYNTHETIC"
    assert table_origin(pd.DataFrame({"data_origin": ["synthetic", None]})) == "MIXED"
    assert table_origin(pd.DataFrame({"patient_id": ["1"]})) == "UNKNOWN"


def test_origin_notice_never_presents_unlabelled_data_as_real():
    for label in ("SYNTHETIC", "MIXED", "UNKNOWN", NOT_RECORDED, "OTHER"):
        level, message = origin_notice(label)
        assert level in {"warning", "error"}
        assert message
    assert "not performance" in origin_notice("SYNTHETIC")[1]
    assert origin_notice(NOT_RECORDED)[0] == "error"
    assert origin_notice("MIXED")[0] == "error"
    assert "not verified" in origin_notice("OTHER")[1]


def test_status_class_checks_negative_words_first():
    assert status_class("PASS") == "ok"
    assert status_class("eligible") == "ok"
    assert status_class("not_eligible") == "bad"
    assert status_class("ineligible") == "bad"
    assert status_class("invalid") == "bad"
    assert status_class("FAIL") == "bad"
    assert status_class("development_only") == "warn"
    assert status_class("DEVELOPMENT_ONLY") == "warn"
    assert status_class("data_origin: SYNTHETIC") == "warn"
    assert status_class("data_origin: NOT_RECORDED") == "warn"
    assert status_class("Report available") == "warn"


def test_report_status_and_experiment_detection():
    assert report_status({"status": "PASS"}) == "PASS"
    assert report_status({"usage_class": "development_only"}) == "development_only"
    assert report_status({"x": 1}) == "Report available"
    assert report_status([1]) == "JSON artifact"
    assert is_experiment_report({"test_metrics": {}})
    assert is_experiment_report({"freeze_verified": False})
    assert not is_experiment_report({"status": "PASS"})
    assert not is_experiment_report(None)


def test_strict_eligibility_is_the_project_gate_unchanged():
    frame = pd.DataFrame({"patient_id": ["1"], "image_path": ["a.png"], "target_value": [10.0]})
    assert strict_eligibility(frame) == assess_quantitative_eligibility(frame)
    assert strict_eligibility(frame)["status"] == "FAIL"


def test_exact_duplicate_groups_counts_cross_patient_copies(tmp_path):
    a, b, c = (tmp_path / n for n in ("a.png", "b.png", "c.png"))
    a.write_bytes(b"same")
    b.write_bytes(b"same")
    c.write_bytes(b"other")
    frame = pd.DataFrame({
        "patient_id": ["1", "2", "3", "4"],
        "image_path": [str(a), str(b), str(c), str(tmp_path / "missing.png")],
    })
    groups = exact_duplicate_groups(frame)
    assert groups.columns.tolist() == ["sha256", "images", "patients"]
    assert len(groups) == 1
    assert groups.loc[0, "images"] == 2
    assert groups.loc[0, "patients"] == 2


def test_exact_duplicate_groups_without_required_columns_is_empty():
    assert exact_duplicate_groups(pd.DataFrame({"x": [1]})).empty
