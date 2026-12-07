"""Software tests for the Mendeley Neonatal Jaundice audit (synthetic fixture only)."""
import hashlib
import json
import sys

import numpy as np
import pytest
from PIL import Image

from smartbio import cli
from smartbio.mendeley_neonatal_audit import (
    VERDICT_DEVELOPMENT_ONLY,
    VERDICT_FAIL,
    audit_mendeley_neonatal,
)

FOLDERS = {"fid-f": "Forehead", "fid-s": "Sternum"}


def _record(root, entries, licence="CC BY 4.0", description=None):
    source = root / "_source"
    source.mkdir(parents=True, exist_ok=True)
    record = {
        "doi": {"id": "10.17632/yfsz6c36vc.1"},
        "name": "synthetic",
        "version": 1,
        "data_licence": {"short_name": licence, "url": "http://example.invalid"},
        "contributors": [{"first_name": "A", "last_name": "B"}],
        "institutions": [{"name": "X"}],
        "description": description or (
            "Images: Forehead and sternum images of 3 infants, saved in jpg format "
            "(8 x 8 pixels). TSB levels were determined via blood samples."
        ),
        "files": entries,
    }
    (source / "dataset.json").write_text(json.dumps(record), encoding="utf-8")
    (source / "folders.json").write_text(
        json.dumps([{"id": k, "name": v} for k, v in FOLDERS.items()]), encoding="utf-8")


def _dataset(tmp_path, n=3, *, duplicate_across_folders=False, extra_entries=()):
    root = tmp_path / "Mendeley"
    entries = []
    for folder_id, folder in FOLDERS.items():
        (root / folder).mkdir(parents=True)
        for i in range(1, n + 1):
            value = 30 * i + (0 if duplicate_across_folders else len(folder))
            path = root / folder / f"{i}.jpg"
            Image.fromarray(np.full((8, 8, 3), value, dtype=np.uint8)).save(path)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            entries.append({"filename": path.name, "folder_id": folder_id,
                            "content_details": {"sha256_hash": digest, "size": path.stat().st_size}})
    _record(root, entries + list(extra_entries))
    return root


def test_complete_but_unlabelled_dataset_is_development_only(tmp_path):
    report = audit_mendeley_neonatal(_dataset(tmp_path))
    assert report["verdict"] == VERDICT_DEVELOPMENT_ONLY
    assert report["integrity_errors"] == []
    assert report["files"]["sha256_verified"] == 6
    assert report["images"]["readable"] == 6
    assert report["targets"]["tsb_values_published"] is False
    assert report["strict_contract"]["quantitative_gate_status"] == "FAIL"
    assert report["model_training_or_evaluation"] == "none"


def test_nothing_is_inferred_for_identity_target_or_acquisition(tmp_path):
    report = audit_mendeley_neonatal(_dataset(tmp_path))
    fields = report["strict_contract"]["fields_provided"]
    assert fields["identity"]["patient_id"] is False
    assert not any(fields["target"].values())
    assert not any(fields["acquisition"].values())
    assert fields["roi"]["roi_x0"] is False
    assert report["identity"]["cross_folder_pairing_documented"] is False


def test_published_claims_are_reported_as_unverified(tmp_path):
    claims = audit_mendeley_neonatal(_dataset(tmp_path))["source"]["declared_claims_unverified"]
    assert claims["declared_infants"] == 3
    assert claims["declares_tsb_from_blood"] is True


def test_sha256_mismatch_fails(tmp_path):
    root = _dataset(tmp_path)
    Image.fromarray(np.zeros((8, 8, 3), dtype=np.uint8)).save(root / "Forehead" / "1.jpg")
    report = audit_mendeley_neonatal(root)
    assert report["verdict"] == VERDICT_FAIL
    assert report["files"]["sha256_mismatched"] == 1


def test_missing_file_fails(tmp_path):
    root = _dataset(tmp_path)
    (root / "Sternum" / "2.jpg").unlink()
    report = audit_mendeley_neonatal(root)
    assert report["verdict"] == VERDICT_FAIL
    assert report["files"]["missing_locally"] == 1


def test_unreadable_image_fails(tmp_path):
    root = tmp_path / "Mendeley"
    (root / "Forehead").mkdir(parents=True)
    bad = root / "Forehead" / "1.jpg"
    bad.write_bytes(b"not an image")
    _record(root, [{"filename": "1.jpg", "folder_id": "fid-f",
                    "content_details": {"sha256_hash": hashlib.sha256(b"not an image").hexdigest(),
                                        "size": 12}}])
    report = audit_mendeley_neonatal(root)
    assert report["verdict"] == VERDICT_FAIL
    assert report["images"]["unreadable"] == 1


def test_wrong_licence_fails(tmp_path):
    root = _dataset(tmp_path)
    record = json.loads((root / "_source" / "dataset.json").read_text(encoding="utf-8"))
    _record(root, record["files"], licence="CC BY-NC 4.0")
    assert audit_mendeley_neonatal(root)["verdict"] == VERDICT_FAIL


def test_duplicates_across_folders_are_counted(tmp_path):
    report = audit_mendeley_neonatal(_dataset(tmp_path, duplicate_across_folders=True))
    assert report["duplicates"]["exact_duplicate_groups_across_folders"] == 3


def test_a_tabular_file_in_the_record_blocks_the_no_target_conclusion(tmp_path):
    root = _dataset(tmp_path)
    record = json.loads((root / "_source" / "dataset.json").read_text(encoding="utf-8"))
    (root / "Forehead" / "labels.csv").write_text("x\n1\n", encoding="utf-8")
    digest = hashlib.sha256((root / "Forehead" / "labels.csv").read_bytes()).hexdigest()
    record["files"].append({"filename": "labels.csv", "folder_id": "fid-f",
                            "content_details": {"sha256_hash": digest, "size": 4}})
    _record(root, record["files"])
    report = audit_mendeley_neonatal(root)
    assert report["files"]["record_tabular_or_document_files"] == ["labels.csv"]
    assert report["targets"]["tsb_values_published"] is None


def test_report_is_aggregate_only(tmp_path):
    root = _dataset(tmp_path)
    text = json.dumps(audit_mendeley_neonatal(root))
    assert str(root) not in text
    assert "1.jpg" not in text


def test_cli_writes_the_report(tmp_path, monkeypatch, capsys):
    root = _dataset(tmp_path)
    output = tmp_path / "out" / "audit.json"
    monkeypatch.setattr(sys, "argv", ["smartbio", "mendeley-neonatal-audit",
                                      "--root", str(root), "--output", str(output)])
    cli.main()
    assert json.loads(output.read_text(encoding="utf-8"))["verdict"] == VERDICT_DEVELOPMENT_ONLY


def test_cli_refuses_to_overwrite(tmp_path, monkeypatch):
    root = _dataset(tmp_path)
    output = tmp_path / "audit.json"
    output.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["smartbio", "mendeley-neonatal-audit",
                                      "--root", str(root), "--output", str(output)])
    with pytest.raises(SystemExit):
        cli.main()
