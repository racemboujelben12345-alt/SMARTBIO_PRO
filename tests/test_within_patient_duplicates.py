"""W2: content repeated inside one patient is a pseudo-replicate.

Primary analysis: deduplicate (one copy per patient and content). Sensitivity
analysis: exclude affected patients after an identical split, so every other
patient keeps its primary-analysis partition. Synthetic data only; original
files and the exclusion manifest are never modified.
"""
import hashlib
import json
import sys

import cv2
import numpy as np
import pandas as pd
import pytest

from smartbio import cli
from smartbio.exclusions import (
    apply_within_patient_policy,
    prepare_rows,
    within_patient_duplicate_patients,
)
from smartbio.provenance_audit import audit_partition_image_content
from smartbio.schema import read_canonical_csv


def _dataset(tmp_path, n_patients=24, images_per_patient=3, same_content=()):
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


# Patient P000: images 0 and 1 identical (like suffixes -1/-2).
# Patient P005: images 16 and 17 identical (like suffixes -2/-3).
REPEATS = [(1, 0), (16, 17)]


def _prepared(tmp_path, policy, same_content=REPEATS):
    df = read_canonical_csv(_dataset(tmp_path, same_content=same_content))
    return prepare_rows(df, within_patient_duplicates=policy)


# --- policy unit tests ----------------------------------------------------------

def test_deduplicate_keeps_one_copy_with_smallest_image_id(tmp_path):
    df, inv, summary = _prepared(tmp_path, "deduplicate")
    assert len(df) == 72 - 2
    p0 = df[df["patient_id"] == "P000"]["image_id"].tolist()
    p5 = df[df["patient_id"] == "P005"]["image_id"].tolist()
    assert p0 == ["P000:0", "P000:2"]        # P000:1 dropped (copy of P000:0)
    assert p5 == ["P005:0", "P005:1"]        # P005:2 dropped (copy of P005:1)
    assert summary["within_patient_duplicate_policy"] == "deduplicate"
    assert summary["within_patient_duplicate_groups"] == 2
    assert summary["within_patient_affected_patients"] == 2
    assert summary["within_patient_rows_removed"] == 2
    assert summary["within_patient_patients_removed"] == 0
    assert within_patient_duplicate_patients(inv) == set()


def test_exclude_patients_drops_every_row_of_affected_patients(tmp_path):
    df, _, summary = _prepared(tmp_path, "exclude_patients")
    assert len(df) == 72 - 6
    assert not df["patient_id"].isin(["P000", "P005"]).any()
    assert summary["within_patient_patients_removed"] == 2
    assert summary["within_patient_rows_removed"] == 6


def test_keep_changes_nothing_but_counts(tmp_path):
    df, inv, summary = _prepared(tmp_path, "keep")
    assert len(df) == 72
    assert summary["within_patient_duplicate_groups"] == 2
    assert summary["within_patient_rows_removed"] == 0
    assert within_patient_duplicate_patients(inv) == {"P000", "P005"}


def test_default_policy_is_deduplicate(tmp_path):
    df = read_canonical_csv(_dataset(tmp_path, same_content=REPEATS))
    assert prepare_rows(df)[2]["within_patient_duplicate_policy"] == "deduplicate"


def test_unknown_policy_is_refused(tmp_path):
    df = read_canonical_csv(_dataset(tmp_path, n_patients=4))
    with pytest.raises(ValueError, match="within-patient duplicate policy"):
        prepare_rows(df, within_patient_duplicates="drop_some")


def test_no_repeats_is_a_no_op(tmp_path):
    df, _, summary = _prepared(tmp_path, "deduplicate", same_content=())
    assert len(df) == 72
    assert summary["within_patient_duplicate_groups"] == 0


def test_cross_patient_duplicates_are_still_refused(tmp_path):
    df = read_canonical_csv(_dataset(tmp_path, same_content=[(0, 3)]))  # P000 vs P001
    with pytest.raises(ValueError, match="more than one patient"):
        prepare_rows(df, within_patient_duplicates="deduplicate")


def test_summary_carries_no_identifiers_or_hashes(tmp_path):
    _, inv, summary = _prepared(tmp_path, "exclude_patients")
    text = json.dumps(summary)
    assert "P000" not in text and "P005" not in text
    assert not any(str(h) in text for h in inv["sha256"].dropna())


def test_unhashed_rows_are_left_alone():
    df = pd.DataFrame({"patient_id": ["A", "A"], "image_id": ["A:0", "A:1"],
                       "image_path": ["a0", "a1"]})
    inv = df.assign(sha256=[None, None])
    kept, _, summary = apply_within_patient_policy(df, inv, "deduplicate")
    assert len(kept) == 2 and summary["within_patient_duplicate_groups"] == 0


def test_original_files_are_never_modified(tmp_path):
    csv = _dataset(tmp_path, same_content=REPEATS)
    files = sorted(tmp_path.glob("*"))
    before = {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    prepare_rows(read_canonical_csv(csv), within_patient_duplicates="exclude_patients")
    assert {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in files} == before


# --- CLI integration ------------------------------------------------------------

def _cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["smartbio", *argv])
    cli.main()


def _assignment(base):
    out = {}
    for name in ("train", "validation", "test"):
        frame = pd.read_csv(f"{base}_bilirubin_{name}.csv", dtype={"patient_id": "string"})
        out.update({pid: name for pid in frame["patient_id"]})
    return out


def _partitions(base):
    return {name: pd.read_csv(f"{base}_bilirubin_{name}.csv",
                              dtype={"patient_id": "string", "image_id": "string"})
            for name in ("train", "validation", "test")}


def test_cli_split_deduplicates_by_default(tmp_path, monkeypatch, capsys):
    csv = _dataset(tmp_path, same_content=REPEATS)
    base = tmp_path / "out" / "primary"
    _cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base))
    parts = _partitions(base)
    assert sum(len(p) for p in parts.values()) == 70
    assert sum(p["patient_id"].nunique() for p in parts.values()) == 24
    printed = capsys.readouterr().out
    assert '"within_patient_duplicate_policy": "deduplicate"' in printed
    # The deduplicated partitions pass the W4 frozen content check.
    assert audit_partition_image_content(parts)["status"] == "PASS"


def test_cli_sensitivity_keeps_every_other_patient_in_its_primary_partition(tmp_path, monkeypatch, capsys):
    csv = _dataset(tmp_path, same_content=REPEATS)
    primary, sensitivity = tmp_path / "out" / "primary", tmp_path / "out" / "sensitivity"
    _cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(primary))
    capsys.readouterr()
    _cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(sensitivity),
         "--within-patient-duplicates", "exclude-patients")
    summary = json.loads(capsys.readouterr().out)["exclusions"]
    assert summary["rows_kept"] == 72 - 6
    assert summary["within_patient_rows_removed"] == 6
    assert summary["within_patient_patients_removed"] == 2
    primary_map, sensitivity_map = _assignment(primary), _assignment(sensitivity)
    assert set(primary_map) - set(sensitivity_map) == {"P000", "P005"}
    assert all(primary_map[pid] == part for pid, part in sensitivity_map.items())
    parts = _partitions(sensitivity)
    assert sum(len(p) for p in parts.values()) == 72 - 6
    assert audit_partition_image_content(parts)["status"] == "PASS"


def test_frozen_content_check_refuses_undeduplicated_partitions(tmp_path):
    df = read_canonical_csv(_dataset(tmp_path, n_patients=6, same_content=[(1, 0)]))
    with pytest.raises(ValueError, match="repeated within one patient"):
        audit_partition_image_content({"train": df.iloc[:9], "test": df.iloc[9:]})


def test_cli_audit_reports_within_patient_duplicate_patients(tmp_path, monkeypatch):
    csv = _dataset(tmp_path, same_content=REPEATS)
    out = tmp_path / "audit"
    with pytest.raises(SystemExit):  # duplicates and missing metadata fail the audit
        _cli(monkeypatch, "audit", "--metadata", str(csv), "--output", str(out))
    report = json.loads((out / "FINAL_DATA_AUDIT.json").read_text(encoding="utf-8"))
    assert report["within_patient_duplicate_patients"] == 2
    assert report["records"] == 72  # the audit describes the data; it removes nothing
