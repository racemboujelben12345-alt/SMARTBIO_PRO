"""Cross-patient duplicate images must block patient-level splitting (synthetic data)."""
import json
import sys

import cv2
import numpy as np
import pandas as pd
import pytest

from smartbio import cli
from smartbio.audit import cross_patient_duplicate_groups


def _run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["smartbio", *argv])
    cli.main()


def _dataset(tmp_path, n_patients=20, images_per_patient=2, same_content=()):
    """One row per image, distinct content unless listed in same_content.

    same_content: (row_a, row_b) pairs whose images get identical bytes.
    """
    rows = []
    for p in range(n_patients):
        for k in range(images_per_patient):
            i = len(rows)
            path = tmp_path / f"img_{i}.png"
            cv2.imwrite(str(path), np.full((32, 32, 3), i, dtype=np.uint8))
            rows.append({
                "patient_id": f"P{p:03d}", "image_id": f"P{p:03d}:{k}", "image_path": str(path),
                "source_dataset": "synthetic", "biomarker": "bilirubin",
                "target_value": 5.0 + p, "target_unit": "mg/dL",
            })
    for a, b in same_content:
        (tmp_path / f"img_{b}.png").write_bytes((tmp_path / f"img_{a}.png").read_bytes())
    csv = tmp_path / "canonical.csv"
    pd.DataFrame(rows).to_csv(csv, index=False)
    return csv


def test_cross_patient_groups_ignore_within_patient_duplicates():
    inv = pd.DataFrame({
        "patient_id": ["A", "A", "B", "C", "D"],
        "sha256": ["h1", "h1", "h2", "h2", None],
    })
    groups = cross_patient_duplicate_groups(inv)
    assert groups["sha256"].tolist() == ["h2"]
    assert groups.loc[0, "n_images"] == 2
    assert groups.loc[0, "n_patients"] == 2


def test_cross_patient_groups_empty_inventory():
    groups = cross_patient_duplicate_groups(pd.DataFrame({"patient_id": [], "sha256": []}))
    assert groups.empty
    assert list(groups.columns) == ["sha256", "n_images", "n_patients"]


def test_split_refuses_identical_image_across_patients(tmp_path, monkeypatch):
    # Row 0 belongs to P000, row 2 to P001: identical bytes across two patients.
    csv = _dataset(tmp_path, same_content=[(0, 2)])
    base = tmp_path / "splits" / "s"
    with pytest.raises(SystemExit, match="SPLIT REFUSED: 1 identical image"):
        _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base))
    assert not list((tmp_path / "splits").glob("*.csv"))


def test_split_allows_duplicates_within_one_patient(tmp_path, monkeypatch):
    # Rows 0 and 1 both belong to P000: same patient, same partition. Not a
    # leakage risk, so the split proceeds; the repeated copy is deduplicated.
    csv = _dataset(tmp_path, same_content=[(0, 1)])
    base = tmp_path / "splits" / "s"
    _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base))
    parts = [pd.read_csv(f"{base}_bilirubin_{n}.csv", dtype={"patient_id": "string"})
             for n in ("train", "validation", "test")]
    assert sum(len(p) for p in parts) == 39
    assert sum(p["patient_id"].nunique() for p in parts) == 20


def test_split_refuses_missing_images(tmp_path, monkeypatch):
    csv = _dataset(tmp_path)
    (tmp_path / "img_5.png").unlink()
    with pytest.raises(SystemExit, match="SPLIT REFUSED: 1 image"):
        _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(tmp_path / "s"))


def test_audit_reports_cross_patient_duplicate_count(tmp_path, monkeypatch):
    csv = _dataset(tmp_path, n_patients=5, same_content=[(0, 2), (4, 6)])
    out = tmp_path / "audit"
    with pytest.raises(SystemExit):  # duplicates and missing quantitative metadata fail the audit
        _run_cli(monkeypatch, "audit", "--metadata", str(csv), "--output", str(out))
    report = json.loads((out / "FINAL_DATA_AUDIT.json").read_text(encoding="utf-8"))
    assert report["cross_patient_duplicate_groups"] == 2
    assert report["checks"]["exact_duplicate_free"] is False
    assert report["data_integrity_passed"] is False
