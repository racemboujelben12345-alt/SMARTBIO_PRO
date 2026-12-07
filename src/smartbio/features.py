"""Biophysical and color feature extraction for SmartBio optical acquisitions."""
from __future__ import annotations

from pathlib import Path
from dataclasses import dataclass
import cv2
import numpy as np
import pandas as pd

from .biophysics import chromaticity, relative_optical_density, srgb_to_linear
from .optical_pipeline import OpticalPreprocessConfig, preprocess_roi
from .roi import (
    image_dimensions_from_values,
    roi_box_from_values,
    validate_roi_geometry,
    validate_roi_type,
)
from .schema import read_canonical_csv


@dataclass(frozen=True)
class FeatureConfig:
    eps: float = 1e-8
    include_std: bool = True
    include_ratios: bool = True
    include_relative_od: bool = False


def _validate_rgb(rgb: np.ndarray) -> np.ndarray:
    x = np.asarray(rgb, dtype=float)
    if x.ndim != 3 or x.shape[-1] != 3:
        raise ValueError("Expected an RGB ROI with shape HxWx3.")
    if x.shape[0] < 1 or x.shape[1] < 1:
        raise ValueError("RGB ROI must not be empty.")
    if not np.isfinite(x).all():
        raise ValueError("RGB ROI contains non-finite values.")
    return np.clip(x, 0.0, 255.0)


def _safe_ratio(a: float, b: float, eps: float) -> float:
    if not np.isfinite(a) or not np.isfinite(b):
        raise ValueError("Ratio inputs must be finite.")
    return float(a / max(abs(b), eps))


def extract_biophysical_features(rgb, *, reference=None,
                                 config: FeatureConfig | None = None) -> dict[str, float]:
    """Extract interpretable ROI-level optical/color features."""
    config = config or FeatureConfig()
    if config.eps <= 0 or not np.isfinite(config.eps):
        raise ValueError("eps must be finite and > 0.")

    x = _validate_rgb(rgb)
    linear = srgb_to_linear(x)
    mean = linear.mean(axis=(0, 1))
    features = {
        "linear_r_mean": float(mean[0]),
        "linear_g_mean": float(mean[1]),
        "linear_b_mean": float(mean[2]),
        "linear_total_mean": float(mean.sum()),
    }
    if config.include_std:
        std = linear.std(axis=(0, 1))
        features.update({
            "linear_r_std": float(std[0]),
            "linear_g_std": float(std[1]),
            "linear_b_std": float(std[2]),
        })

    chroma = chromaticity(x, eps=config.eps).mean(axis=(0, 1))
    features.update({
        "chrom_r_mean": float(chroma[0]),
        "chrom_g_mean": float(chroma[1]),
        "chrom_b_mean": float(chroma[2]),
    })

    if config.include_ratios:
        features.update({
            "r_over_g": _safe_ratio(mean[0], mean[1], config.eps),
            "r_over_b": _safe_ratio(mean[0], mean[2], config.eps),
            "g_over_b": _safe_ratio(mean[1], mean[2], config.eps),
        })

    if config.include_relative_od:
        if reference is None:
            raise ValueError("reference is required when include_relative_od=True.")
        ref = _validate_rgb(reference)
        if ref.shape != x.shape:
            raise ValueError("reference must have the same shape as rgb.")
        od = relative_optical_density(x, ref, eps=config.eps)
        od_mean = od.mean(axis=(0, 1))
        features.update({
            "relative_od_r_mean": float(od_mean[0]),
            "relative_od_g_mean": float(od_mean[1]),
            "relative_od_b_mean": float(od_mean[2]),
        })

    if not np.isfinite(list(features.values())).all():
        raise ValueError("Feature extraction produced non-finite values.")
    return features


GATED_PROVENANCE_FIELDS = (
    "biomarker",
    "roi_type",
    "quality_status",
    "calibration_id",
    "calibration_status",
    "valid_fraction",
    "saturation_fraction",
    "n_valid_pixels",
)

# Every quantitative feature column either feature extractor can emit. A row
# that failed the quality gate must never carry a value in any of them.
QUANTITATIVE_FEATURE_COLUMNS = (
    "linear_r_mean", "linear_g_mean", "linear_b_mean", "linear_total_mean",
    "linear_r_std", "linear_g_std", "linear_b_std",
    "chrom_r_mean", "chrom_g_mean", "chrom_b_mean",
    "r_over_g", "r_over_b", "g_over_b",
    "relative_od_r_mean", "relative_od_g_mean", "relative_od_b_mean",
)


class QualityGateFailure(ValueError):
    """An ROI failed optical quality control.

    ``diagnostics`` keeps the QC measurements of the failed ROI (quality
    status, valid/saturation fractions, valid-pixel count, calibration
    provenance) for audit. They are diagnostics only: no quantitative feature
    is ever computed for, or attached to, a failed ROI.
    """

    def __init__(self, message: str, diagnostics: dict[str, object]):
        super().__init__(message)
        self.diagnostics = dict(diagnostics)


def _features_from_linear_pixels(values: np.ndarray, config: FeatureConfig) -> dict[str, float]:
    """Compute ROI features from an Nx3 array of valid linear-RGB pixels."""
    mean = values.mean(axis=0)
    features = {
        "linear_r_mean": float(mean[0]),
        "linear_g_mean": float(mean[1]),
        "linear_b_mean": float(mean[2]),
        "linear_total_mean": float(mean.sum()),
    }
    if config.include_std:
        std = values.std(axis=0)
        features.update({
            "linear_r_std": float(std[0]),
            "linear_g_std": float(std[1]),
            "linear_b_std": float(std[2]),
        })
    total = values.sum(axis=1, keepdims=True)
    chroma = (values / np.maximum(total, config.eps)).mean(axis=0)
    features.update({
        "chrom_r_mean": float(chroma[0]),
        "chrom_g_mean": float(chroma[1]),
        "chrom_b_mean": float(chroma[2]),
    })
    if config.include_ratios:
        features.update({
            "r_over_g": _safe_ratio(mean[0], mean[1], config.eps),
            "r_over_b": _safe_ratio(mean[0], mean[2], config.eps),
            "g_over_b": _safe_ratio(mean[1], mean[2], config.eps),
        })
    return features


def extract_quality_gated_features(
    rgb,
    *,
    biomarker: str,
    roi_type: str,
    config: FeatureConfig | None = None,
    optical_config: OpticalPreprocessConfig | None = None,
    channel_gains=None,
    calibration_id: str | None = None,
) -> dict[str, object]:
    """Extract ROI features only through the optical quality gate.

    Order: biomarker/ROI contract -> optical preprocessing (sRGB linearization,
    saturation mask, optional traceable channel gains) -> quality gate ->
    features computed on valid (non-clipped) linear pixels only.

    A failed ROI raises ValueError: it never yields downstream features.
    Provenance (biomarker, ROI, quality status, calibration ID/status, valid
    and saturation fractions) is returned with every feature row.
    """
    config = config or FeatureConfig()
    if config.eps <= 0 or not np.isfinite(config.eps):
        raise ValueError("eps must be finite and > 0.")
    if config.include_relative_od:
        raise ValueError(
            "Relative OD is not supported in the quality-gated path: it needs a "
            "matched reference acquisition with its own quality control."
        )

    biomarker_key = str(biomarker or "").strip().lower()
    roi_key = str(roi_type or "").strip().lower()
    if not biomarker_key or biomarker_key in {"nan", "none"}:
        raise ValueError("biomarker is required for quality-gated feature extraction.")
    if not roi_key or roi_key in {"nan", "none"}:
        raise ValueError("roi_type is required for quality-gated feature extraction.")
    validate_roi_type(biomarker_key, roi_key)

    # A calibration ID is a claim that a calibration was applied. Refuse it
    # without the gains, so uncalibrated features never carry a calibration ID.
    if str(calibration_id or "").strip() and channel_gains is None:
        raise ValueError(
            "calibration_id was supplied without channel_gains; refusing to label "
            "uncalibrated features with a calibration ID."
        )

    result = preprocess_roi(
        rgb,
        config=optical_config,
        channel_gains=channel_gains,
        calibration_id=calibration_id,
    )
    provenance = {
        "biomarker": biomarker_key,
        "roi_type": roi_key,
        "quality_status": result.quality_status,
        "calibration_id": result.calibration_id,
        "calibration_status": "calibrated" if channel_gains is not None else "uncalibrated",
        "valid_fraction": result.valid_fraction,
        "saturation_fraction": result.saturation_fraction,
        "n_valid_pixels": int(np.count_nonzero(result.valid_mask)),
    }
    if result.quality_status != "PASS":
        raise QualityGateFailure(
            "ROI failed optical quality control "
            f"(valid_fraction={result.valid_fraction:.3f}); no features extracted.",
            {**provenance, "quality_status": "FAIL"},
        )
    if provenance["n_valid_pixels"] == 0:
        raise QualityGateFailure(
            "ROI has no valid pixels; no features extracted.",
            {**provenance, "quality_status": "FAIL"},
        )

    values = result.linear_rgb[result.valid_mask]
    features = _features_from_linear_pixels(values, config)
    if not np.isfinite(list(features.values())).all():
        raise ValueError("Feature extraction produced non-finite values.")
    return {**provenance, **features}


# Backward-compatible acquisition helpers retained from the previous feature API.
def load_rgb(path):
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Cannot read image: {path}")
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def center_roi(image, fraction=0.60):
    if not 0 < fraction <= 1:
        raise ValueError("fraction must be in (0,1]")
    h, w = image.shape[:2]
    rh, rw = max(1, int(h * fraction)), max(1, int(w * fraction))
    y, x = (h - rh) // 2, (w - rw) // 2
    return image[y:y + rh, x:x + rw]


def _declared_dimensions(row):
    """Return metadata image dimensions, or None when neither is declared."""
    keys = ("image_width", "image_height")
    present = [k for k in keys if k in row.index and pd.notna(row[k])]
    if not present:
        return None
    if len(present) != len(keys):
        raise ValueError("image_width and image_height must be declared together.")
    return image_dimensions_from_values(row["image_width"], row["image_height"])


def roi_from_metadata(image, row):
    """Crop the metadata ROI after the shared ROI geometry contract.

    Uses the same ``validate_roi_geometry`` as the validator, intake, benchmark
    gate, quantitative runner and quality-check CLI, against the decoded image
    size. Declared image dimensions must match the decoded image.
    """
    keys = ("roi_x0", "roi_y0", "roi_x1", "roi_y1")
    if all(k in row.index and pd.notna(row[k]) for k in keys):
        box = roi_box_from_values(*(row[k] for k in keys))
        h, w = image.shape[:2]
        declared = _declared_dimensions(row)
        if declared is not None and declared != (w, h):
            raise ValueError(
                f"Declared image size {declared[0]}x{declared[1]} does not match "
                f"the decoded image size {w}x{h}."
            )
        validate_roi_geometry(box, image_width=w, image_height=h)
        return image[box.y0:box.y1, box.x0:box.x1].copy()
    if "roi_type" in row.index and pd.notna(row.get("roi_type")):
        raise ValueError("roi_type is specified but ROI coordinates are missing; refusing to use a center ROI.")
    raise ValueError("Explicit ROI coordinates are required for scientific feature extraction.")


def extract(path, roi=None, roi_fraction=0.60, *, allow_demo_center_roi=False):
    """Legacy entry point; scientific default still requires an explicit ROI."""
    image = load_rgb(path)
    if roi is None:
        if not allow_demo_center_roi:
            raise ValueError("Explicit anatomical ROI is required; center ROI is demo-only and must be explicitly enabled.")
        rgb = center_roi(image, roi_fraction)
    else:
        rgb = roi
    return extract_biophysical_features(rgb)


def _row_text(row, key):
    value = row.get(key) if key in row.index else None
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    text = str(value).strip()
    return text or None


CALIBRATION_GAIN_COLUMNS = ("calibration_gain_r", "calibration_gain_g", "calibration_gain_b")


def _row_channel_gains(row):
    """Read per-channel calibration gains from metadata; all three or none."""
    present = [c for c in CALIBRATION_GAIN_COLUMNS
               if c in row.index and not pd.isna(row[c]) and str(row[c]).strip()]
    if not present:
        return None
    if len(present) != len(CALIBRATION_GAIN_COLUMNS):
        raise ValueError(
            "channel_gains must supply all of " + ", ".join(CALIBRATION_GAIN_COLUMNS) + "."
        )
    try:
        return [float(row[c]) for c in CALIBRATION_GAIN_COLUMNS]
    except (TypeError, ValueError) as exc:
        raise ValueError("channel_gains must be numeric.") from exc


def extract_dataset(metadata_csv, output_csv, *, require_explicit_roi=True,
                    quality_gated=False):
    df = (metadata_csv.copy() if isinstance(metadata_csv, pd.DataFrame)
          else read_canonical_csv(metadata_csv))
    if "image_path" not in df:
        raise ValueError("image_path is required.")
    rows = []
    for _, row in df.iterrows():
        item = row.to_dict()
        try:
            image = load_rgb(row["image_path"])
            if quality_gated:
                roi = roi_from_metadata(image, row)
                item.update(extract_quality_gated_features(
                    roi,
                    biomarker=_row_text(row, "biomarker"),
                    roi_type=_row_text(row, "roi_type"),
                    channel_gains=_row_channel_gains(row),
                    calibration_id=_row_text(row, "calibration_id"),
                ))
            elif require_explicit_roi:
                roi = roi_from_metadata(image, row)
                item.update(extract_biophysical_features(roi))
            else:
                item.update(extract(row["image_path"], allow_demo_center_roi=True))
            item["feature_error"] = None
        except Exception as exc:
            item["feature_error"] = str(exc)
            if quality_gated:
                # Keep the QC measurements of a failed ROI for audit, but never
                # a quantitative feature value, even one carried in the input.
                if isinstance(exc, QualityGateFailure):
                    item.update(exc.diagnostics)
                for column in QUANTITATIVE_FEATURE_COLUMNS:
                    if column in item:
                        item[column] = np.nan
                item["quality_status"] = "FAIL"
        rows.append(item)
    out = pd.DataFrame(rows)
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_csv, index=False)
    return out
