"""Integration tests: optical preprocessing -> quality gate -> features."""
import numpy as np
import pandas as pd
import pytest
import cv2

from smartbio.features import (
    FeatureConfig,
    extract_biophysical_features,
    extract_dataset,
    extract_quality_gated_features,
)
from smartbio.optical_pipeline import OpticalPreprocessConfig


def rgb(value=128, shape=(16, 16, 3)):
    return np.full(shape, value, dtype=np.uint8)


def gated(image, **kwargs):
    kwargs.setdefault("biomarker", "bilirubin")
    kwargs.setdefault("roi_type", "forehead")
    return extract_quality_gated_features(image, **kwargs)


def test_valid_roi_returns_features_with_provenance():
    out = gated(rgb())
    assert out["quality_status"] == "PASS"
    assert out["biomarker"] == "bilirubin"
    assert out["roi_type"] == "forehead"
    assert out["calibration_id"] is None
    assert out["calibration_status"] == "uncalibrated"
    assert out["n_valid_pixels"] == 16 * 16
    numeric = [v for k, v in out.items() if k.startswith(("linear_", "chrom_", "r_over", "g_over"))]
    assert numeric and np.isfinite(numeric).all()


def test_matches_legacy_features_when_no_pixel_is_masked():
    rng = np.random.default_rng(0)
    image = rng.integers(20, 240, size=(12, 12, 3), dtype=np.uint8)
    out = gated(image)
    legacy = extract_biophysical_features(image)
    for key, value in legacy.items():
        assert out[key] == pytest.approx(value)


def test_failed_roi_never_produces_features():
    image = rgb()
    image[:10] = 255
    with pytest.raises(ValueError, match="failed optical quality control"):
        gated(image, optical_config=OpticalPreprocessConfig(min_valid_fraction=0.80))


def test_saturated_pixels_are_excluded_from_features():
    image = rgb(100)
    image[0, 0] = [255, 255, 255]
    out = gated(image)
    clean = gated(rgb(100))
    assert out["n_valid_pixels"] == 16 * 16 - 1
    assert out["saturation_fraction"] == pytest.approx(1 / 256)
    assert out["linear_r_mean"] == pytest.approx(clean["linear_r_mean"])


def test_calibration_id_preserved_and_gains_applied():
    out = gated(rgb(), channel_gains=[2.0, 1.0, 1.0], calibration_id="cal-v1")
    assert out["calibration_id"] == "cal-v1"
    assert out["calibration_status"] == "calibrated"
    assert out["r_over_g"] == pytest.approx(2.0)


def test_gains_without_calibration_id_rejected():
    with pytest.raises(ValueError, match="calibration_id"):
        gated(rgb(), channel_gains=[1.0, 1.0, 1.0])


@pytest.mark.parametrize("gains", [[1.0, np.nan, 1.0], [1.0, -1.0, 1.0], [1.0, 1.0]])
def test_invalid_calibration_gains_rejected(gains):
    with pytest.raises(ValueError, match="channel_gains"):
        gated(rgb(), channel_gains=gains, calibration_id="cal-v1")


@pytest.mark.parametrize("roi_type", [None, "", "nan"])
def test_missing_roi_type_rejected(roi_type):
    with pytest.raises(ValueError, match="roi_type"):
        gated(rgb(), roi_type=roi_type)


def test_roi_incompatible_with_biomarker_rejected():
    with pytest.raises(ValueError, match="not validated"):
        gated(rgb(), biomarker="bilirubin", roi_type="conjunctiva")


def test_missing_biomarker_rejected():
    with pytest.raises(ValueError, match="biomarker"):
        gated(rgb(), biomarker=None)


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_nonfinite_pixels_rejected(bad):
    image = rgb().astype(float)
    image[0, 0, 1] = bad
    with pytest.raises(ValueError, match="non-finite"):
        gated(image)


@pytest.mark.parametrize("shape", [(0, 4, 3), (4, 4), (4, 4, 4)])
def test_empty_or_malformed_roi_rejected(shape):
    with pytest.raises(ValueError, match="HxWx3"):
        gated(np.zeros(shape, dtype=np.uint8))


def test_out_of_range_pixels_rejected():
    image = rgb().astype(float)
    image[0, 0, 0] = 300
    with pytest.raises(ValueError, match=r"\[0, 255\]"):
        gated(image)


def test_relative_od_not_silently_computed_in_gated_path():
    with pytest.raises(ValueError, match="Relative OD"):
        gated(rgb(), config=FeatureConfig(include_relative_od=True))


def test_gated_extraction_is_deterministic():
    rng = np.random.default_rng(42)
    image = rng.integers(10, 245, size=(20, 20, 3), dtype=np.uint8)
    assert gated(image) == gated(image)


def _write(path, array):
    cv2.imwrite(str(path), cv2.cvtColor(array, cv2.COLOR_RGB2BGR))


def test_extract_dataset_quality_gated_records_pass_and_fail(tmp_path):
    good = tmp_path / "good.png"
    bad = tmp_path / "bad.png"
    _write(good, rgb(120, (40, 40, 3)))
    clipped = rgb(120, (40, 40, 3))
    clipped[:30] = 255
    _write(bad, clipped)
    meta = pd.DataFrame([
        {"image_path": str(good), "biomarker": "bilirubin", "roi_type": "sternum",
         "roi_x0": 0, "roi_y0": 0, "roi_x1": 40, "roi_y1": 40, "calibration_id": "cal-7",
         "calibration_gain_r": 1.0, "calibration_gain_g": 1.0, "calibration_gain_b": 1.0},
        {"image_path": str(bad), "biomarker": "bilirubin", "roi_type": "sternum",
         "roi_x0": 0, "roi_y0": 0, "roi_x1": 40, "roi_y1": 40, "calibration_id": None},
        {"image_path": str(good), "biomarker": "bilirubin", "roi_type": None,
         "roi_x0": 0, "roi_y0": 0, "roi_x1": 40, "roi_y1": 40, "calibration_id": None},
    ])
    csv = tmp_path / "meta.csv"
    meta.to_csv(csv, index=False)

    out = extract_dataset(csv, tmp_path / "features.csv", quality_gated=True)

    assert out.loc[0, "quality_status"] == "PASS"
    assert pd.isna(out.loc[0, "feature_error"])
    assert np.isfinite(out.loc[0, "linear_r_mean"])
    assert out.loc[0, "calibration_id"] == "cal-7"
    assert out.loc[0, "calibration_status"] == "calibrated"

    for idx in (1, 2):
        assert out.loc[idx, "quality_status"] == "FAIL"
        assert isinstance(out.loc[idx, "feature_error"], str)
        assert pd.isna(out.loc[idx, "linear_r_mean"])
    assert "quality control" in out.loc[1, "feature_error"]
    assert "roi_type" in out.loc[2, "feature_error"]


# --- Calibration traceability: a calibration ID is never recorded without gains ---

def test_calibration_id_without_gains_rejected():
    with pytest.raises(ValueError, match="without channel_gains"):
        gated(rgb(), calibration_id="cal-v1")


def _calibration_meta(tmp_path, **overrides):
    image = tmp_path / "roi.png"
    _write(image, rgb(120, (40, 40, 3)))
    row = {"image_path": str(image), "biomarker": "bilirubin", "roi_type": "sternum",
           "roi_x0": 0, "roi_y0": 0, "roi_x1": 40, "roi_y1": 40,
           "calibration_id": None, "calibration_gain_r": None,
           "calibration_gain_g": None, "calibration_gain_b": None}
    row.update(overrides)
    csv = tmp_path / "meta.csv"
    pd.DataFrame([row]).to_csv(csv, index=False)
    return extract_dataset(csv, tmp_path / "features.csv", quality_gated=True).iloc[0]


def test_extract_dataset_applies_metadata_gains(tmp_path):
    out = _calibration_meta(tmp_path, calibration_id="cal-v2", calibration_gain_r=2.0,
                            calibration_gain_g=1.0, calibration_gain_b=1.0)
    assert out["quality_status"] == "PASS"
    assert out["calibration_id"] == "cal-v2"
    assert out["calibration_status"] == "calibrated"
    assert out["r_over_g"] == pytest.approx(2.0)


def test_extract_dataset_uncalibrated_row_carries_no_calibration_id(tmp_path):
    out = _calibration_meta(tmp_path)
    assert out["quality_status"] == "PASS"
    assert out["calibration_status"] == "uncalibrated"
    assert pd.isna(out["calibration_id"])


def test_extract_dataset_calibration_id_without_gains_fails_closed(tmp_path):
    out = _calibration_meta(tmp_path, calibration_id="cal-v2")
    assert out["quality_status"] == "FAIL"
    assert "without channel_gains" in out["feature_error"]
    assert "linear_r_mean" not in out.index or pd.isna(out["linear_r_mean"])


def test_extract_dataset_gains_without_calibration_id_fails_closed(tmp_path):
    out = _calibration_meta(tmp_path, calibration_gain_r=1.0, calibration_gain_g=1.0,
                            calibration_gain_b=1.0)
    assert out["quality_status"] == "FAIL"
    assert "calibration_id" in out["feature_error"]


def test_extract_dataset_partial_gains_fail_closed(tmp_path):
    out = _calibration_meta(tmp_path, calibration_id="cal-v2", calibration_gain_r=1.0)
    assert out["quality_status"] == "FAIL"
    assert "all of calibration_gain_r" in out["feature_error"]


def test_extract_dataset_invalid_gains_fail_closed(tmp_path):
    out = _calibration_meta(tmp_path, calibration_id="cal-v2", calibration_gain_r=1.0,
                            calibration_gain_g=-1.0, calibration_gain_b=1.0)
    assert out["quality_status"] == "FAIL"
    assert "channel_gains" in out["feature_error"]
