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
    _write(good, rgb(120, (50, 50, 3)))
    clipped = rgb(120, (50, 50, 3))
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
    _write(image, rgb(120, (50, 50, 3)))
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


# --- E: one ROI geometry contract on every path, quality-gated included ---

from smartbio.features import (  # noqa: E402
    QUANTITATIVE_FEATURE_COLUMNS,
    QualityGateFailure,
    roi_from_metadata,
)
from smartbio.feature_contract import validate_feature_table  # noqa: E402
from smartbio.roi import ROIBox, validate_roi_geometry  # noqa: E402


def _gated_row(tmp_path, *, size=50, value=120, clip_rows=0, **roi):
    image = rgb(value, (size, size, 3))
    if clip_rows:
        image[:clip_rows] = 255
    path = tmp_path / "roi.png"
    _write(path, image)
    row = {"image_path": str(path), "biomarker": "bilirubin", "roi_type": "sternum",
           "roi_x0": 0, "roi_y0": 0, "roi_x1": 40, "roi_y1": 40}
    row.update(roi)
    csv = tmp_path / "meta.csv"
    pd.DataFrame([row]).to_csv(csv, index=False)
    return csv


@pytest.mark.parametrize("roi,reason", [
    ({"roi_x1": 50, "roi_y1": 50}, "area fraction"),    # whole image: 100% > 95%
    ({"roi_x1": 4, "roi_y1": 40}, "minimum allowed"),   # 4 px wide < 8 px
])
def test_quality_gated_path_applies_validate_roi_geometry(tmp_path, roi, reason):
    """Before E these ROIs reached the quality gate with only bounds checks."""
    out = extract_dataset(_gated_row(tmp_path, **roi), tmp_path / "f.csv",
                          quality_gated=True).iloc[0]
    assert out["quality_status"] == "FAIL"
    assert reason in out["feature_error"]
    for column in QUANTITATIVE_FEATURE_COLUMNS:
        assert column not in out.index or pd.isna(out[column]), column


def test_quality_gated_and_legacy_paths_reject_the_same_roi(tmp_path):
    csv = _gated_row(tmp_path, roi_x1=50, roi_y1=50)
    gated_out = extract_dataset(csv, tmp_path / "g.csv", quality_gated=True).iloc[0]
    legacy_out = extract_dataset(csv, tmp_path / "l.csv").iloc[0]
    assert gated_out["feature_error"] == legacy_out["feature_error"]
    assert "area fraction" in gated_out["feature_error"]
    with pytest.raises(ValueError, match="area fraction"):
        validate_roi_geometry(ROIBox(0, 0, 50, 50), image_width=50, image_height=50)


def test_roi_from_metadata_rejects_tiny_roi():
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    row = pd.Series({"roi_x0": 0, "roi_y0": 0, "roi_x1": 5, "roi_y1": 50})
    with pytest.raises(ValueError, match="minimum allowed geometry"):
        roi_from_metadata(image, row)


def test_roi_from_metadata_rejects_declared_size_mismatch():
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    row = pd.Series({"roi_x0": 10, "roi_y0": 10, "roi_x1": 50, "roi_y1": 50,
                     "image_width": 200, "image_height": 100})
    with pytest.raises(ValueError, match="does not match the decoded image size"):
        roi_from_metadata(image, row)


def test_roi_from_metadata_requires_both_declared_dimensions():
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    row = pd.Series({"roi_x0": 10, "roi_y0": 10, "roi_x1": 50, "roi_y1": 50,
                     "image_width": 100})
    with pytest.raises(ValueError, match="declared together"):
        roi_from_metadata(image, row)


def test_roi_from_metadata_accepts_matching_declared_size():
    image = np.zeros((80, 100, 3), dtype=np.uint8)
    row = pd.Series({"roi_x0": 10, "roi_y0": 10, "roi_x1": 50, "roi_y1": 50,
                     "image_width": 100.0, "image_height": 80.0})
    assert roi_from_metadata(image, row).shape == (40, 40, 3)


# --- F: FAIL ROIs keep diagnostics, never quantitative features ---

def test_failed_roi_raises_quality_gate_failure_with_diagnostics():
    image = rgb()
    image[:10] = 255
    with pytest.raises(QualityGateFailure) as info:
        gated(image, channel_gains=[1.0, 1.0, 1.0], calibration_id="cal-v1")
    diag = info.value.diagnostics
    assert diag["quality_status"] == "FAIL"
    assert diag["valid_fraction"] == pytest.approx(6 / 16)
    assert diag["saturation_fraction"] == pytest.approx(10 / 16)
    assert diag["n_valid_pixels"] == 6 * 16
    assert diag["calibration_id"] == "cal-v1"
    assert diag["calibration_status"] == "calibrated"
    assert diag["biomarker"] == "bilirubin" and diag["roi_type"] == "forehead"
    assert not set(diag) & set(QUANTITATIVE_FEATURE_COLUMNS)


def test_fully_saturated_roi_reports_zero_valid_pixels():
    with pytest.raises(QualityGateFailure) as info:
        gated(rgb(255))
    assert info.value.diagnostics["n_valid_pixels"] == 0
    assert info.value.diagnostics["valid_fraction"] == 0.0


def test_extract_dataset_keeps_fail_diagnostics_without_features(tmp_path):
    csv = _gated_row(tmp_path, clip_rows=30)  # 30 of 40 ROI rows clipped
    out = extract_dataset(csv, tmp_path / "f.csv", quality_gated=True).iloc[0]
    assert out["quality_status"] == "FAIL"
    assert "quality control" in out["feature_error"]
    assert out["valid_fraction"] == pytest.approx(0.25)
    assert out["saturation_fraction"] == pytest.approx(0.75)
    assert out["n_valid_pixels"] == 10 * 40
    assert out["calibration_status"] == "uncalibrated"
    for column in QUANTITATIVE_FEATURE_COLUMNS:
        assert column not in out.index or pd.isna(out[column]), column

    written = pd.read_csv(tmp_path / "f.csv").iloc[0]
    assert written["valid_fraction"] == pytest.approx(0.25)
    assert written["quality_status"] == "FAIL"


def test_extract_dataset_blanks_stale_features_on_failed_roi(tmp_path):
    csv = _gated_row(tmp_path, clip_rows=30)
    meta = pd.read_csv(csv)
    meta["linear_r_mean"] = 0.5   # stale value from an earlier run
    meta["r_over_g"] = 1.2
    meta.to_csv(csv, index=False)
    out = extract_dataset(csv, tmp_path / "f.csv", quality_gated=True).iloc[0]
    assert out["quality_status"] == "FAIL"
    assert pd.isna(out["linear_r_mean"]) and pd.isna(out["r_over_g"])


def test_non_qc_failure_carries_no_fabricated_diagnostics(tmp_path):
    csv = _gated_row(tmp_path, roi_x1=50, roi_y1=50)  # geometry failure
    out = extract_dataset(csv, tmp_path / "f.csv", quality_gated=True).iloc[0]
    assert out["quality_status"] == "FAIL"
    assert "valid_fraction" not in out.index or pd.isna(out["valid_fraction"])


@pytest.mark.parametrize("column", ["valid_fraction", "saturation_fraction", "n_valid_pixels"])
def test_fail_diagnostics_are_never_accepted_as_model_features(tmp_path, column):
    good = tmp_path / "good"
    bad = tmp_path / "bad"
    good.mkdir(), bad.mkdir()
    ok = extract_dataset(_gated_row(good), good / "f.csv", quality_gated=True)
    failed = extract_dataset(_gated_row(bad, clip_rows=30), bad / "f.csv", quality_gated=True)
    table = pd.concat([ok, failed], ignore_index=True)
    errors = validate_feature_table({"train": table}, [column, "linear_r_mean"])
    assert any("Forbidden model input" in e and column in e for e in errors)
    assert any("did not pass optical quality control" in e for e in errors)
