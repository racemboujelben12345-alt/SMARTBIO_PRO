import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from smartbio import cli

ROOT = Path(__file__).resolve().parents[1]


def test_quality_cli_runs_on_one_synthetic_image_without_changing_source(tmp_path, monkeypatch):
    images = tmp_path / "synthetic-images"
    images.mkdir()

    # Alternating mid/high RGB values give the engineering gate a synthetic,
    # high-contrast fixture without clipped pixels. This is not a patient image.
    yy, xx = np.indices((64, 64))
    pattern = np.where((xx + yy) % 2 == 0, 20, 235).astype(np.uint8)
    rgb = np.repeat(pattern[:, :, None], 3, axis=2)
    image_path = images / "checkerboard.bmp"
    Image.fromarray(rgb).save(image_path)
    before = hashlib.sha256(image_path.read_bytes()).hexdigest()

    output = tmp_path / "quality-output"
    config = ROOT / "configs" / "quality_gate" / "njn_v1.yaml"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "smartbio",
            "quality",
            "--images",
            str(images),
            "--config",
            str(config),
            "--output",
            str(output),
        ],
    )

    cli.main()

    summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    rows = (output / "quality.csv").read_text(encoding="utf-8")

    assert summary["records"] == 1
    assert summary["quality_status_counts"] == {"PASS": 1, "REVIEW": 0, "FAIL": 0}
    assert summary["raw_images_modified"] is False
    assert summary["scientific_status"] == "engineering_audit_only"
    assert "not clinical thresholds" in summary["note"]
    assert "checkerboard.bmp" in rows
    assert rows.splitlines()[1].endswith(",PASS")
    assert hashlib.sha256(image_path.read_bytes()).hexdigest() == before
