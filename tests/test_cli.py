import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from smartbio import cli


def _run_cli(monkeypatch, argv: list[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["smartbio", *argv])
    cli.main()


def test_cli_canonicalize_and_split_preserve_leading_zero_identities(tmp_path, monkeypatch):
    # Create distinct, readable temporary images for the split integrity guard.
    for i in range(1, 11):
        pixels = np.full((16, 16, 3), 20 + i * 15, dtype=np.uint8)
        Image.fromarray(pixels).save(tmp_path / f"img_{i:02d}.jpg")

    raw_csv = tmp_path / "raw.csv"
    pd.DataFrame([
        {
            "pid": f"{i:04d}",
            "iid": f"{100 + i:04d}",
            "aid": f"{10 + i:04d}",
            "rid": f"{i:04d}",
            "img": str(tmp_path / f"img_{i:02d}.jpg"),
            "hb": 11.5 + 0.2 * i,
        }
        for i in range(1, 11)
    ]).to_csv(raw_csv, index=False)

    mapping_yaml = tmp_path / "mapping.yaml"
    mapping_yaml.write_text(
        "\n".join([
            "columns:",
            "  patient_id: pid",
            "  image_id: iid",
            "  acquisition_id: aid",
            "  reference_measurement_id: rid",
            "  image_path: img",
            "  target_value: hb",
        ]),
        encoding="utf-8",
    )

    canonical_csv = tmp_path / "canonical.csv"
    _run_cli(
        monkeypatch,
        [
            "canonicalize",
            "--metadata", str(raw_csv),
            "--mapping", str(mapping_yaml),
            "--dataset", "synthetic-cli-test",
            "--biomarker", "hemoglobin",
            "--unit", "g/dL",
            "--output", str(canonical_csv),
        ],
    )

    canonical = pd.read_csv(
        canonical_csv,
        dtype={
            "patient_id": "string",
            "image_id": "string",
            "acquisition_id": "string",
            "reference_measurement_id": "string",
        },
    )
    expected_pids = [f"{i:04d}" for i in range(1, 11)]
    assert canonical["patient_id"].tolist() == expected_pids
    assert canonical["image_id"].tolist() == [f"{100 + i:04d}" for i in range(1, 11)]
    assert canonical["acquisition_id"].tolist() == [f"{10 + i:04d}" for i in range(1, 11)]
    assert canonical["reference_measurement_id"].tolist() == expected_pids

    split_prefix = tmp_path / "splits" / "hb"
    _run_cli(
        monkeypatch,
        [
            "split",
            "--metadata", str(canonical_csv),
            "--output", str(split_prefix),
        ],
    )

    observed_patients = []
    for part_name in ("train", "validation", "test"):
        part_path = Path(f"{split_prefix}_hemoglobin_{part_name}.csv")
        assert part_path.exists()
        part = pd.read_csv(part_path, dtype={"patient_id": "string", "acquisition_id": "string"})
        observed_patients.extend(part["patient_id"].tolist())
    assert sorted(observed_patients) == expected_pids

    # Exercise the content-aware CLI using synthetic images only.
    content_prefix = tmp_path / "content-splits" / "neojaundice"
    assert not content_prefix.parent.exists()

    _run_cli(
        monkeypatch,
        [
            "content-split",
            "--metadata", str(canonical_csv),
            "--output", str(content_prefix),
            "--seed", "42",
        ],
    )

    content_parts = {}
    for name in ("train", "validation", "test"):
        part_path = Path(f"{content_prefix}_{name}.csv")
        assert part_path.is_file()
        content_parts[name] = pd.read_csv(
            part_path,
            dtype={"patient_id": "string", "image_id": "string"},
        )

    manifest_path = Path(f"{content_prefix}_manifest.json")
    assert manifest_path.is_file()

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["total_images"] == len(canonical)
    assert sum(
        len(part) for part in content_parts.values()
    ) == len(canonical)
    assert manifest["all_input_rows_retained"] is True
    assert manifest["patient_overlap"] is False
    assert manifest["exact_sha256_overlap"] is False
    assert manifest["clinical_validation_claimed"] is False

    observed_content_patients = [
        patient
        for part in content_parts.values()
        for patient in part["patient_id"].tolist()
    ]
    assert sorted(observed_content_patients) == expected_pids


@pytest.mark.parametrize(
    ("x0", "y0", "x1", "y1", "should_pass"),
    [
        (0, 0, 2, 2, False),      # below 8x8 minimum & 1% area fraction
        (0, 0, 100, 100, False),  # exceeds 95% max area fraction
        (10, 10, 50, 50, True),   # valid 40x40 ROI (16% area)
    ],
)
def test_cli_optical_audit_enforces_roi_geometry(tmp_path, monkeypatch, x0, y0, x1, y1, should_pass):
    img_path = tmp_path / "sample.png"
    Image.fromarray(np.full((100, 100, 3), 128, dtype=np.uint8)).save(img_path)

    meta_csv = tmp_path / "meta.csv"
    pd.DataFrame([{
        "patient_id": "0001",
        "image_id": "0001-1",
        "image_path": str(img_path),
        "biomarker": "hemoglobin",
        "roi_type": "conjunctiva",
        "roi_x0": x0,
        "roi_y0": y0,
        "roi_x1": x1,
        "roi_y1": y1,
    }]).to_csv(meta_csv, index=False)

    out_csv = tmp_path / "optical_audit.csv"
    argv = [
        "optical-audit",
        "--metadata", str(meta_csv),
        "--output", str(out_csv),
    ]
    if should_pass:
        _run_cli(monkeypatch, argv)
        result = pd.read_csv(out_csv)
        assert bool(result.loc[0, "passed"]) is True
    else:
        with pytest.raises(SystemExit, match="OPTICAL AUDIT FAILED"):
            _run_cli(monkeypatch, argv)
        result = pd.read_csv(out_csv)
        assert bool(result.loc[0, "passed"]) is False
        assert "ROI" in str(result.loc[0, "error"])


def test_cli_content_split_refuses_unreadable_images_without_outputs(
    tmp_path, monkeypatch
):
    image_path = tmp_path / "unreadable.jpg"
    image_path.write_bytes(b"not-a-valid-image")

    metadata_csv = tmp_path / "canonical.csv"
    pd.DataFrame([{
        "patient_id": "0001",
        "image_id": "0001-1",
        "image_path": str(image_path),
        "biomarker": "bilirubin",
        "target_value": 12.0,
    }]).to_csv(metadata_csv, index=False)

    output_prefix = tmp_path / "content_split" / "neojaundice"

    with pytest.raises(
        SystemExit,
        match="0 missing images and 1 unreadable images",
    ):
        _run_cli(
            monkeypatch,
            [
                "content-split",
                "--metadata", str(metadata_csv),
                "--output", str(output_prefix),
            ],
        )

    expected_outputs = [
        Path(f"{output_prefix}_{name}.csv")
        for name in ("train", "validation", "test")
    ]
    expected_outputs.append(Path(f"{output_prefix}_manifest.json"))

    assert all(not path.exists() for path in expected_outputs)


def test_cli_ingest_sewa_accepts_explicit_target_kind(tmp_path, monkeypatch, capsys):
    source = tmp_path / "sewa.csv"
    pd.DataFrame([{
        "participant_uuid": "participant-01",
        "cbc_hgb_gdl": 10.2,
        "haemoglobin_gdl": 11.4,
        "image_conjunctiva": "participant-01/conj.jpg",
    }]).to_csv(source, index=False)
    output = tmp_path / "venous_canonical.csv"

    _run_cli(
        monkeypatch,
        [
            "ingest-sewa",
            "--metadata", str(source),
            "--output", str(output),
            "--target-kind", "venous",
        ],
    )

    result = pd.read_csv(output)
    import json
    report = json.loads(capsys.readouterr().out)

    assert result["target_value"].tolist() == [11.4]
    assert result["reference_method"].tolist() == ["venous_blood_draw"]
    assert report["target_kind"] == "venous"
    assert report["quantitative_ready"] is False
    assert report["status"] == "DEVELOPMENT_ONLY"


def test_cli_ingest_yakimov_reports_development_only_status(
    tmp_path, monkeypatch, capsys
):
    import json

    images_dir = tmp_path / "yakimov_images"
    images_dir.mkdir()

    Image.new("RGB", (80, 60), color=(120, 130, 140)).save(
        images_dir / "0001.jpg",
        format="PNG",
    )

    metadata = tmp_path / "yakimov_metadata.csv"
    pd.DataFrame([{
        "PATIENT_ID": "0001",
        "HB_LEVEL_GperL": 125.0,
        "NAIL_BOUNDING_BOXES": json.dumps([
            [5, 5, 20, 20],
            [5, 25, 20, 40],
            [5, 45, 20, 60],
        ]),
        "SKIN_BOUNDING_BOXES": json.dumps([
            [25, 5, 45, 20],
            [25, 25, 45, 40],
            [25, 45, 45, 60],
        ]),
    }]).to_csv(metadata, index=False)

    output_dir = tmp_path / "yakimov_output"

    _run_cli(
        monkeypatch,
        [
            "ingest-yakimov",
            "--metadata", str(metadata),
            "--images", str(images_dir),
            "--output-dir", str(output_dir),
        ],
    )

    report = json.loads(capsys.readouterr().out)
    canonical = pd.read_csv(
        output_dir / "canonical.csv",
        dtype={"patient_id": "string"},
    )
    rois = pd.read_csv(output_dir / "roi_annotations.csv")

    assert canonical["patient_id"].tolist() == ["0001"]
    assert canonical["target_value"].tolist() == [12.5]
    assert len(rois) == 6
    assert report["records"] == 1
    assert report["patients"] == 1
    assert report["roi_annotations"] == 6
    assert report["quantitative_ready"] is False
    assert report["status"] == "DEVELOPMENT_ONLY"
