"""Acquisition-level controls for quantitative smartphone imaging.

The acquisition contract is a fail-closed metadata layer. It does not infer
missing camera state and it does not turn consumer RGB/JPEG into spectroscopy.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping

import numpy as np
import pandas as pd

from .white_balance import is_locked_white_balance

REQUIRED_QUANTITATIVE_FIELDS = {
    "device_model", "exposure_us", "iso", "white_balance_mode",
    "working_distance_mm", "incidence_angle_deg", "illumination",
}

ALLOWED_ILLUMINATION = {"flash", "ambient", "controlled_led", "reference"}


@dataclass(frozen=True)
class AcquisitionContract:
    """Immutable declaration of the acquisition state used for a record."""

    device_model: str
    exposure_us: float
    iso: float
    white_balance_mode: str
    working_distance_mm: float
    incidence_angle_deg: float
    illumination: str
    raw_available: bool = False

    def __post_init__(self) -> None:
        text_fields = {
            "device_model": self.device_model,
            "white_balance_mode": self.white_balance_mode,
            "illumination": self.illumination,
        }
        for name, value in text_fields.items():
            if _missing(value) or not str(value).strip():
                raise ValueError(f"{name} must be non-empty.")

        numeric = {
            "exposure_us": self.exposure_us,
            "iso": self.iso,
            "working_distance_mm": self.working_distance_mm,
            "incidence_angle_deg": self.incidence_angle_deg,
        }
        for name, value in numeric.items():
            numeric_value = _numeric_field(value, name)
            if numeric_value <= 0 and name != "incidence_angle_deg":
                raise ValueError(f"{name} must be positive.")

        angle = float(self.incidence_angle_deg)
        if not 0 <= angle <= 90:
            raise ValueError("incidence_angle_deg must be in [0, 90].")

        if not is_locked_white_balance(self.white_balance_mode):
            raise ValueError(
                "Quantitative white balance must be explicitly locked/manual/fixed."
            )

        if str(self.illumination).strip().lower() not in ALLOWED_ILLUMINATION:
            raise ValueError(
                f"Unsupported illumination condition: {self.illumination!r}."
            )


def _missing(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    try:
        missing = pd.isna(value)
        return isinstance(missing, (bool, np.bool_)) and bool(missing)
    except (TypeError, ValueError):
        return False


def pd_isna(value) -> bool:
    return _missing(value)


def _parse_raw_available(value) -> bool:
    if _missing(value):
        return False
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)) and int(value) in (0, 1):
        return bool(int(value))
    if isinstance(value, float) and math.isfinite(value) and value in (0.0, 1.0):
        return bool(int(value))
    if isinstance(value, str):
        mapping = {
            "true": True,
            "1": True,
            "yes": True,
            "y": True,
            "false": False,
            "0": False,
            "no": False,
            "n": False,
        }
        parsed = mapping.get(value.strip().lower())
        if parsed is not None:
            return parsed
    raise ValueError("raw_available must be a boolean or an accepted boolean string.")


def _numeric_field(value, field_name: str) -> float:
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(f"{field_name} must be numeric, not boolean.")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{field_name} must be a finite numeric value.") from exc
    if not math.isfinite(result):
        raise ValueError(f"{field_name} must be finite.")
    return result


def _text_field(value, field_name: str, *, lower: bool = False) -> str:
    if _missing(value):
        raise ValueError(f"{field_name} must be non-empty.")
    result = str(value).strip()
    if not result:
        raise ValueError(f"{field_name} must be non-empty.")
    return result.lower() if lower else result


def acquisition_gate(row: Mapping, *, quantitative: bool = True):
    """Validate acquisition metadata without inventing missing values."""
    errors: list[str] = []
    warnings: list[str] = []

    if quantitative:
        for key in sorted(REQUIRED_QUANTITATIVE_FIELDS):
            if key not in row or _missing(row[key]):
                errors.append(f"Missing quantitative acquisition field: {key}")

        if not errors:
            try:
                AcquisitionContract(
                    device_model=_text_field(row["device_model"], "device_model"),
                    exposure_us=_numeric_field(row["exposure_us"], "exposure_us"),
                    iso=_numeric_field(row["iso"], "iso"),
                    white_balance_mode=_text_field(row["white_balance_mode"], "white_balance_mode"),
                    working_distance_mm=_numeric_field(
                        row["working_distance_mm"], "working_distance_mm"
                    ),
                    incidence_angle_deg=_numeric_field(
                        row["incidence_angle_deg"], "incidence_angle_deg"
                    ),
                    illumination=_text_field(row["illumination"], "illumination", lower=True),
                    raw_available=_parse_raw_available(row.get("raw_available", False)),
                )
            except (TypeError, ValueError) as exc:
                errors.append(str(exc))

    raw_illumination = row.get("illumination")
    illumination = "" if _missing(raw_illumination) else str(raw_illumination).strip().lower()
    if illumination and illumination not in ALLOWED_ILLUMINATION:
        warnings.append(
            "Unknown illumination condition; optical comparability is not established."
        )

    raw_wb = row.get("white_balance_mode")
    if not is_locked_white_balance(raw_wb):
        message = (
            "White balance must be explicitly locked/manual/fixed "
            "for quantitative acquisition."
        )
        if quantitative:
            if not any("white balance" in error.lower() for error in errors):
                errors.append(message)
        else:
            warnings.append(
                "White balance is not explicitly locked/manual/fixed; "
                "quantitative color comparison is not established."
            )

    return {"valid": not errors, "errors": errors, "warnings": warnings}


def contract_from_row(row: Mapping) -> AcquisitionContract:
    """Build a strict contract from a metadata row; never impute missing state."""
    result = acquisition_gate(row, quantitative=True)
    if not result["valid"]:
        raise ValueError("Acquisition contract failed: " + "; ".join(result["errors"]))
    return AcquisitionContract(
        device_model=_text_field(row["device_model"], "device_model"),
        exposure_us=_numeric_field(row["exposure_us"], "exposure_us"),
        iso=_numeric_field(row["iso"], "iso"),
        white_balance_mode=_text_field(row["white_balance_mode"], "white_balance_mode", lower=True),
        working_distance_mm=_numeric_field(row["working_distance_mm"], "working_distance_mm"),
        incidence_angle_deg=_numeric_field(row["incidence_angle_deg"], "incidence_angle_deg"),
        illumination=_text_field(row["illumination"], "illumination", lower=True),
        raw_available=_parse_raw_available(row.get("raw_available", False)),
    )
