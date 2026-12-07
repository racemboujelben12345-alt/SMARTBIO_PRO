"""W6: documented quality-gate/ROI thresholds must equal the values the code uses.

The registry (configs/quality_gate/threshold_provenance_v1.yaml) records values;
it does not set them. These tests fail when a value drifts from the registry,
when a new threshold parameter is added without a provenance entry, when an
entry claims scientific provenance without a reference, or when the
documentation omits a threshold. Passing these tests says nothing about whether
a threshold is scientifically right.
"""
import argparse
import dataclasses
import inspect
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml
from PIL import Image

from smartbio import audit, cli, optical, roi
from smartbio.optical_pipeline import OpticalPreprocessConfig
from smartbio.quality import QualityGateConfig, assess_image
from smartbio.quality import gate

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "configs" / "quality_gate" / "threshold_provenance_v1.yaml"
NJN_CONFIG = ROOT / "configs" / "quality_gate" / "njn_v1.yaml"
DOC = ROOT / "docs" / "QUALITY_GATE_THRESHOLD_PROVENANCE.md"

CLASSES = {"publication", "experimental_validation", "empirical_data_analysis",
           "engineering_choice", "unknown"}
NEEDS_REFERENCE = {"publication", "experimental_validation", "empirical_data_analysis"}
PROPOSALS = {"freeze_provisional", "freeze_with_sensitivity", "do_not_freeze",
             "descriptive_only"}
REQUIRED = {"id", "value", "unit", "location", "used_by", "rule", "introduced",
            "provenance_class", "provenance", "reference", "limits", "v1_freeze_proposal"}


def _registry():
    data = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    return {entry["id"]: entry for entry in data["thresholds"]}


def _value(threshold_id):
    return _registry()[threshold_id]["value"]


def _defaults(func):
    return {name: p.default for name, p in inspect.signature(func).parameters.items()
            if p.default is not inspect.Parameter.empty}


# --- registry integrity ---------------------------------------------------------

def test_registry_entries_are_complete_and_unique():
    data = yaml.safe_load(REGISTRY.read_text(encoding="utf-8"))
    ids = [entry["id"] for entry in data["thresholds"]]
    assert len(ids) == len(set(ids))
    for entry in data["thresholds"]:
        assert REQUIRED <= set(entry), entry["id"]
        assert entry["provenance_class"] in CLASSES, entry["id"]
        assert entry["v1_freeze_proposal"] in PROPOSALS, entry["id"]


def test_scientific_provenance_requires_a_reference():
    for entry in _registry().values():
        if entry["provenance_class"] in NEEDS_REFERENCE:
            assert str(entry["reference"]).strip(), f"{entry['id']} claims evidence without a reference"


def test_unknown_provenance_is_stated_and_never_proposed_for_freezing():
    for entry in _registry().values():
        if entry["provenance_class"] == "unknown":
            assert "provenance non établie" in entry["provenance"], entry["id"]
            assert entry["v1_freeze_proposal"] == "do_not_freeze", entry["id"]


def test_every_threshold_is_listed_in_the_documentation():
    rows = [line for line in DOC.read_text(encoding="utf-8").splitlines()
            if line.startswith("| `")]
    for threshold_id, entry in _registry().items():
        row = [line for line in rows if line.startswith(f"| `{threshold_id}` |")]
        assert len(row) == 1, f"{threshold_id} needs exactly one table row"
        assert entry["v1_freeze_proposal"] in row[0], threshold_id


# --- registered values equal the values in use ------------------------------------

def test_image_gate_defaults_and_njn_config_match_registry():
    njn = yaml.safe_load(NJN_CONFIG.read_text(encoding="utf-8"))
    defaults = QualityGateConfig()
    for field in dataclasses.fields(QualityGateConfig):
        registered = _value(f"gate.{field.name}")
        assert getattr(defaults, field.name) == registered, field.name
        assert njn[field.name] == registered, field.name
    assert set(njn) == {f.name for f in dataclasses.fields(QualityGateConfig)}


def test_optical_preprocessing_defaults_match_registry():
    config = OpticalPreprocessConfig()
    assert config.low_code == _value("optical.low_code")
    assert config.high_code == _value("optical.high_code")
    assert config.min_valid_fraction == _value("optical.min_valid_fraction")
    helper = _defaults(optical.saturation_mask)
    assert helper["low"] == _value("optical.saturation_mask_low") == config.low_code
    assert helper["high"] == _value("optical.saturation_mask_high") == config.high_code


def test_roi_geometry_defaults_match_registry():
    defaults = _defaults(roi.validate_roi_geometry)
    for name in ("min_width", "min_height", "min_area_fraction", "max_area_fraction"):
        assert defaults[name] == _value(f"roi.{name}"), name


def test_dataset_audit_bounds_match_registry():
    defaults = _defaults(audit.quality)
    for name in ("min_brightness", "max_brightness", "min_contrast", "min_blur",
                 "max_saturation_fraction"):
        assert defaults[name] == _value(f"audit.{name}"), name
    code = _value("audit.hsv_saturation_code")
    assert f"hsv[:,:,1] >= {code}" in inspect.getsource(audit.quality)


def test_optical_audit_cli_default_matches_registry(monkeypatch):
    captured = {}

    def capture(parser, *args, **kwargs):
        captured["parser"] = parser
        raise SystemExit(0)

    monkeypatch.setattr(sys, "argv", ["smartbio"])
    monkeypatch.setattr(argparse.ArgumentParser, "parse_args", capture)
    with pytest.raises(SystemExit):
        cli.main()
    subparsers = next(a for a in captured["parser"]._actions
                      if isinstance(a, argparse._SubParsersAction))
    default = subparsers.choices["optical-audit"].get_default("min_valid_fraction")
    assert default == _value("optical.cli_min_valid_fraction") == _value("optical.min_valid_fraction")


def _gate_metrics(tmp_path, value):
    path = tmp_path / f"v{value}.png"
    Image.fromarray(np.full((16, 16, 3), value, dtype=np.uint8)).save(path)
    return assess_image(path)


def test_image_gate_clipping_codes_match_registry(tmp_path):
    low, high = _value("gate.low_clip_code"), _value("gate.high_clip_code")
    assert _gate_metrics(tmp_path, low)["low_clip_ratio"] == 1.0
    assert _gate_metrics(tmp_path, low + 1)["low_clip_ratio"] == 0.0
    assert _gate_metrics(tmp_path, high)["high_clip_ratio"] == 1.0
    assert _gate_metrics(tmp_path, high - 1)["high_clip_ratio"] == 0.0


def test_image_gate_metric_constants_match_registry():
    assert gate._ILLUMINATION_GRID_SIZE == _value("gate.illumination_grid")
    percentiles = _value("gate.dynamic_range_percentiles")
    assert f"np.percentile(rgb, {percentiles})" in inspect.getsource(gate.assess_image)


def test_image_gate_status_rule_matches_registry(tmp_path):
    assert _value("gate.status_rule") == "PASS if 0 flags, REVIEW if 1 flag, FAIL if >= 2 flags"
    rng = np.random.default_rng(0)
    path = tmp_path / "noise.png"
    Image.fromarray(rng.integers(0, 256, (40, 40, 3), dtype=np.uint8)).save(path)
    lenient = dict(low_sharpness=0, high_illum_cv=1e9, high_saturation=1, low_dynamic_range=0)
    assert assess_image(path, QualityGateConfig(**lenient))["quality_status"] == "PASS"
    one = {**lenient, "low_sharpness": 1e12}
    assert assess_image(path, QualityGateConfig(**one))["quality_status"] == "REVIEW"
    two = {**one, "low_dynamic_range": 1e6}
    assert assess_image(path, QualityGateConfig(**two))["quality_status"] == "FAIL"


# --- new threshold parameters must be registered ---------------------------------

def test_every_threshold_parameter_in_code_is_registered():
    registered = set(_registry())
    expected = {f"gate.{f.name}" for f in dataclasses.fields(QualityGateConfig)}
    expected |= {f"optical.{f.name}" for f in dataclasses.fields(OpticalPreprocessConfig)
                 if f.type not in (bool, "bool")}
    expected |= {f"roi.{name}" for name in _defaults(roi.validate_roi_geometry)}
    expected |= {f"audit.{name}" for name in _defaults(audit.quality)}
    expected |= {f"optical.saturation_mask_{name}" for name in _defaults(optical.saturation_mask)}
    missing = expected - registered
    assert not missing, f"threshold parameter(s) without provenance entry: {sorted(missing)}"
