"""SHA-256 exclusion manifest: validation, application and pipeline integration.

Synthetic data only. Row i belongs to patient P{i // 2:03d} (two images each).
"""
from datetime import date, timedelta
import hashlib
import json
import sys

import cv2
import numpy as np
import pandas as pd
import pytest

from smartbio import cli
from smartbio.exclusions import (
    MANIFEST_COLUMNS,
    ExclusionManifestError,
    load_exclusion_manifest,
    prepare_rows,
)
from smartbio.schema import read_canonical_csv

TODAY = date.today().isoformat()


def _run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["smartbio", *argv])
    cli.main()


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dataset(tmp_path, n_patients=20, same_content=()):
    rows = []
    for i in range(n_patients * 2):
        path = tmp_path / f"img_{i}.png"
        cv2.imwrite(str(path), np.full((32, 32, 3), i, dtype=np.uint8))
        pid = f"PATIENT-SECRET-{i // 2:03d}"
        rows.append({
            "patient_id": pid, "image_id": f"{pid}:{i % 2}", "image_path": str(path),
            "source_dataset": "synthetic", "biomarker": "bilirubin",
            "target_value": 5.0 + i, "target_unit": "mg/dL",
        })
    for a, b in same_content:
        (tmp_path / f"img_{b}.png").write_bytes((tmp_path / f"img_{a}.png").read_bytes())
    csv = tmp_path / "canonical.csv"
    pd.DataFrame(rows).to_csv(csv, index=False)
    return csv, rows


def _manifest(tmp_path, entries, name="manifest.csv"):
    path = tmp_path / name
    frame = pd.DataFrame(entries, columns=list(MANIFEST_COLUMNS) + ["notes"])
    frame.to_csv(path, index=False)
    return path


def _entry(sha, copies=2, status="under_investigation", **overrides):
    entry = {"sha256": sha, "status": status, "reason": "cross_patient_exact_duplicate",
             "date_recorded": TODAY, "expected_copies": copies, "notes": ""}
    entry.update(overrides)
    return entry


def _split_ids(base):
    parts = [read_canonical_csv(f"{base}_bilirubin_{n}.csv") for n in ("train", "validation", "test")]
    return pd.concat(parts)


# --- 1. all copies of a conflicting hash are excluded --------------------------

def test_split_excludes_every_copy_of_conflicting_content(tmp_path, monkeypatch):
    csv, rows = _dataset(tmp_path, same_content=[(0, 2)])  # P000 and P001 share content
    manifest = _manifest(tmp_path, [_entry(_sha(tmp_path / "img_0.png"))])
    base = tmp_path / "splits" / "s"
    _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base),
             "--exclusions", str(manifest))
    kept = set(_split_ids(base)["image_path"])
    assert str(tmp_path / "img_0.png") not in kept
    assert str(tmp_path / "img_2.png") not in kept
    assert len(kept) == len(rows) - 2


def test_summary_counts_by_status(tmp_path):
    csv, _ = _dataset(tmp_path, same_content=[(0, 2), (4, 6)])
    manifest = _manifest(tmp_path, [
        _entry(_sha(tmp_path / "img_0.png"), status="confirmed_exclusion"),
        _entry(_sha(tmp_path / "img_4.png")),
    ])
    kept, _, summary = prepare_rows(read_canonical_csv(csv), manifest)
    assert summary["excluded_groups"] == 2
    assert summary["excluded_images"] == 4
    assert summary["excluded_images_by_status"] == {"confirmed_exclusion": 2, "under_investigation": 2}
    assert summary["excluded_images_by_reason"] == {"cross_patient_exact_duplicate": 4}
    assert summary["cross_patient_duplicate_groups_before"] == 2
    assert summary["cross_patient_duplicate_groups_unresolved"] == 0
    assert summary["rows_kept"] == len(kept) == 36


# --- 2. original images are preserved -------------------------------------------

def test_original_files_are_never_modified_or_deleted(tmp_path, monkeypatch):
    csv, _ = _dataset(tmp_path, same_content=[(0, 2)])
    before = {p.name: _sha(p) for p in tmp_path.glob("img_*.png")}
    manifest = _manifest(tmp_path, [_entry(before["img_0.png"])])
    _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(tmp_path / "s"),
             "--exclusions", str(manifest))
    after = {p.name: _sha(p) for p in tmp_path.glob("img_*.png")}
    assert after == before
    assert len(read_canonical_csv(csv)) == 40  # canonical input untouched


# --- 3. duplicates within one patient are not manifest exclusions ----------------

def test_within_patient_duplicates_are_deduplicated_not_excluded(tmp_path, monkeypatch):
    csv, rows = _dataset(tmp_path, same_content=[(0, 1), (4, 6)])  # (0,1) same patient
    manifest = _manifest(tmp_path, [_entry(_sha(tmp_path / "img_4.png"))])
    base = tmp_path / "s"
    _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base),
             "--exclusions", str(manifest))
    kept = set(_split_ids(base)["image_path"])
    # The patient keeps one copy (smallest image_id); the manifest removes both
    # cross-patient copies (rows 4 and 6).
    assert str(tmp_path / "img_0.png") in kept
    assert str(tmp_path / "img_1.png") not in kept
    assert len(kept) == len(rows) - 3


def test_manifest_entry_for_within_patient_duplicate_is_refused(tmp_path):
    csv, _ = _dataset(tmp_path, same_content=[(0, 1)])
    manifest = _manifest(tmp_path, [_entry(_sha(tmp_path / "img_0.png"))])
    with pytest.raises(ExclusionManifestError, match="not shared by more than one patient"):
        prepare_rows(read_canonical_csv(csv), manifest)


# --- 4. incorrect or unknown hash ------------------------------------------------

def test_unknown_hash_is_refused(tmp_path):
    csv, _ = _dataset(tmp_path, same_content=[(0, 2)])
    manifest = _manifest(tmp_path, [_entry("f" * 64)])
    with pytest.raises(ExclusionManifestError, match="line 2: hash not found"):
        prepare_rows(read_canonical_csv(csv), manifest)


def test_copy_count_mismatch_is_refused(tmp_path):
    csv, _ = _dataset(tmp_path, same_content=[(0, 2)])
    manifest = _manifest(tmp_path, [_entry(_sha(tmp_path / "img_0.png"), copies=3)])
    with pytest.raises(ExclusionManifestError, match="expected 3 copies, found 2"):
        prepare_rows(read_canonical_csv(csv), manifest)


def test_split_cli_refuses_bad_manifest(tmp_path, monkeypatch):
    csv, _ = _dataset(tmp_path, same_content=[(0, 2)])
    manifest = _manifest(tmp_path, [_entry("0" * 64)])
    with pytest.raises(SystemExit, match="SPLIT REFUSED: Exclusion manifest does not match"):
        _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(tmp_path / "s"),
                 "--exclusions", str(manifest))
    assert not list(tmp_path.glob("s_*.csv"))


# --- 5. malformed manifests -------------------------------------------------------

@pytest.mark.parametrize("override, message", [
    ({"sha256": "XYZ"}, "64 lowercase hex"),
    ({"sha256": "A" * 64}, "64 lowercase hex"),
    ({"status": "resolved"}, "status must be one of"),
    ({"reason": ""}, "reason must be one of"),
    ({"date_recorded": "06/12/2026"}, "ISO date"),
    ({"date_recorded": (date.today() + timedelta(days=2)).isoformat()}, "in the future"),
    ({"expected_copies": 1}, "integer >= 2"),
    ({"expected_copies": "two"}, "integer >= 2"),
])
def test_malformed_values_are_refused(tmp_path, override, message):
    manifest = _manifest(tmp_path, [_entry("a" * 64, **override)])
    with pytest.raises(ExclusionManifestError, match=message):
        load_exclusion_manifest(manifest)


def test_missing_and_unknown_columns_are_refused(tmp_path):
    path = tmp_path / "m.csv"
    path.write_text("sha256,status,patient_id\n" + "a" * 64 + ",under_investigation,P1\n", encoding="utf-8")
    with pytest.raises(ExclusionManifestError) as exc:
        load_exclusion_manifest(path)
    assert "missing columns" in str(exc.value) and "unknown columns: ['patient_id']" in str(exc.value)


def test_duplicated_hash_rows_are_refused(tmp_path):
    manifest = _manifest(tmp_path, [_entry("a" * 64), _entry("a" * 64)])
    with pytest.raises(ExclusionManifestError, match="listed more than once"):
        load_exclusion_manifest(manifest)


def test_empty_file_is_refused(tmp_path):
    path = tmp_path / "m.csv"
    path.write_text("", encoding="utf-8")
    with pytest.raises(ExclusionManifestError, match="Cannot read"):
        load_exclusion_manifest(path)


def test_repository_template_is_a_valid_empty_manifest():
    manifest = load_exclusion_manifest("configs/exclusions/exclusion_manifest.template.csv")
    assert manifest.empty


# --- 6. no patient identifiers in reports -------------------------------------------

def test_reports_contain_no_patient_ids_or_hashes(tmp_path, monkeypatch, capsys):
    csv, rows = _dataset(tmp_path, n_patients=6, same_content=[(0, 2)])
    sha = _sha(tmp_path / "img_0.png")
    manifest = _manifest(tmp_path, [_entry(sha)])
    out = tmp_path / "audit"
    with pytest.raises(SystemExit):  # missing quantitative metadata still fails the audit
        _run_cli(monkeypatch, "audit", "--metadata", str(csv), "--output", str(out),
                 "--exclusions", str(manifest))
    report_text = (out / "FINAL_DATA_AUDIT.json").read_text(encoding="utf-8")
    report = json.loads(report_text)
    assert report["exclusions"]["excluded_images"] == 2
    assert report["exclusions"]["excluded_images_by_reason"] == {"cross_patient_exact_duplicate": 2}
    assert report["records"] == len(rows) - 2
    printed = capsys.readouterr().out
    for text in (report_text, printed):
        assert "PATIENT-SECRET" not in text
        assert sha not in text


# --- 7. unresolved conflicts block the split --------------------------------------

def test_split_refused_while_a_conflict_remains_unresolved(tmp_path, monkeypatch):
    csv, _ = _dataset(tmp_path, same_content=[(0, 2), (4, 6)])
    manifest = _manifest(tmp_path, [_entry(_sha(tmp_path / "img_0.png"))])  # only one of two
    with pytest.raises(SystemExit, match="SPLIT REFUSED: 1 identical image"):
        _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(tmp_path / "s"),
                 "--exclusions", str(manifest))
    assert not list(tmp_path.glob("s_*.csv"))


def test_quality_gated_features_refuse_unresolved_conflicts(tmp_path, monkeypatch):
    csv, _ = _dataset(tmp_path, n_patients=3, same_content=[(0, 2)])
    with pytest.raises(SystemExit, match="FEATURES REFUSED: 1 identical image"):
        _run_cli(monkeypatch, "features", "--metadata", str(csv),
                 "--output", str(tmp_path / "f.csv"), "--quality-gated")
    assert not (tmp_path / "f.csv").exists()


def test_features_apply_the_manifest(tmp_path, monkeypatch):
    csv, rows = _dataset(tmp_path, n_patients=3, same_content=[(0, 2)])
    manifest = _manifest(tmp_path, [_entry(_sha(tmp_path / "img_0.png"))])
    out = tmp_path / "f.csv"
    _run_cli(monkeypatch, "features", "--metadata", str(csv), "--output", str(out),
             "--quality-gated", "--exclusions", str(manifest))
    assert len(read_canonical_csv(out)) == len(rows) - 2


# --- 8. normal behaviour without conflicts -----------------------------------------

def test_split_without_conflicts_needs_no_manifest(tmp_path, monkeypatch):
    csv, rows = _dataset(tmp_path)
    base = tmp_path / "s"
    _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base))
    assert len(_split_ids(base)) == len(rows)


def test_empty_manifest_excludes_nothing(tmp_path, monkeypatch):
    csv, rows = _dataset(tmp_path)
    base = tmp_path / "s"
    _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base),
             "--exclusions", "configs/exclusions/exclusion_manifest.template.csv")
    assert len(_split_ids(base)) == len(rows)


# --- draft command -------------------------------------------------------------------

def test_draft_lists_conflicts_and_never_overwrites(tmp_path, monkeypatch):
    csv, _ = _dataset(tmp_path, same_content=[(0, 2), (0, 1), (4, 6)])  # (0,1,2) spans 2 patients
    draft = tmp_path / "local" / "exclusions.csv"
    _run_cli(monkeypatch, "exclusions-draft", "--metadata", str(csv), "--output", str(draft))
    manifest = load_exclusion_manifest(draft)
    assert len(manifest) == 2
    assert set(manifest["status"]) == {"under_investigation"}
    assert sorted(manifest["expected_copies"]) == [2, 3]
    with pytest.raises(SystemExit, match="never overwritten"):
        _run_cli(monkeypatch, "exclusions-draft", "--metadata", str(csv), "--output", str(draft))
    # The reviewed draft resolves every conflict, so the split can proceed.
    base = tmp_path / "s"
    _run_cli(monkeypatch, "split", "--metadata", str(csv), "--output", str(base),
             "--exclusions", str(draft))
    assert len(_split_ids(base)) == 40 - 5


def test_draft_refuses_a_path_tracked_by_git(tmp_path, monkeypatch):
    csv, _ = _dataset(tmp_path, n_patients=2, same_content=[(0, 2)])
    tracked = "configs/exclusions/should_not_exist.csv"  # inside the repo, not ignored
    with pytest.raises(SystemExit, match="tracked by git"):
        _run_cli(monkeypatch, "exclusions-draft", "--metadata", str(csv), "--output", tracked)
