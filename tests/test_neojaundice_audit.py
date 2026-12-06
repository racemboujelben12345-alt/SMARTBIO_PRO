"""Software tests for the aggregate NeoJaundice audit (synthetic fixture only)."""
import cv2
import numpy as np
import pandas as pd

from smartbio.neojaundice_audit import audit_neojaundice, load_neojaundice_csv


def _fixture(tmp_path):
    images = tmp_path / "images"
    images.mkdir()
    rows = []
    for pid, blood, treat in (("0001", 5.0, 0), ("0002", 14.0, 1)):
        for k in (1, 2, 3):
            name = f"{pid}-{k}.jpg"
            img = np.full((20, 20, 3), 40 * k + int(pid), dtype=np.uint8)
            cv2.imwrite(str(images / name), img)
            rows.append({"patient_id": pid, "image_idx": name, "gender": "F",
                         "gestational_age": 39, "age(day)": 4.0, "weight": 3200,
                         "blood(mg/dL)": blood, "Treatment": treat})
    csv = tmp_path / "neo.csv"
    pd.DataFrame(rows).to_csv(csv, index=False)
    return csv, images


def test_leading_zero_patient_ids_are_preserved(tmp_path):
    csv, _ = _fixture(tmp_path)
    frame = load_neojaundice_csv(csv)
    assert frame["patient_id"].iloc[0] == "0001"


def test_aggregate_report_and_fail_closed_gate(tmp_path):
    csv, images = _fixture(tmp_path)
    canonical = tmp_path / "canonical.csv"
    report = audit_neojaundice(csv, images, canonical_output=canonical)

    assert report["rows"] == 6
    assert report["patients"] == 2
    assert report["images_per_patient"] == {"3": 2}
    assert report["filename_prefix_matches_patient_id"] is True
    assert report["target_constant_within_patient"] is True
    assert report["treatment_equals_target_gt_12_9"] is True
    assert report["unreadable_images"] == 0
    assert report["exact_duplicate_groups"] == 0
    # Missing ROI/acquisition/provenance must keep the gate closed.
    assert report["quantitative_gate"]["status"] == "FAIL"
    assert report["usage_class"].startswith("development_only")
    assert canonical.is_file()
    # The shared report must not contain patient-level identifiers.
    assert "0001" not in str(report)


def test_exact_duplicates_across_patients_are_detected(tmp_path):
    csv, images = _fixture(tmp_path)
    (images / "0002-1.jpg").write_bytes((images / "0001-1.jpg").read_bytes())
    report = audit_neojaundice(csv, images)
    assert report["exact_duplicate_groups"] == 1
    assert report["exact_duplicate_groups_across_patients"] == 1
