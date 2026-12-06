from dataclasses import dataclass
from typing import Optional

import pandas as pd

CANONICAL_COLUMNS = [
    "patient_id","image_id","image_path","source_dataset","biomarker",
    "target_value","target_unit","target_source","reference_method",
    "reference_measurement_id","reference_type","target_time_delta_min",
    "roi_type","roi_x0","roi_y0","roi_x1","roi_y1","image_width","image_height","device_model","illumination","acquisition_id","exposure_us",
    "iso","white_balance_mode","working_distance_mm","incidence_angle_deg",
    "image_format","bit_depth","raw_available",
]

# Identifier columns: labels, never numbers. Reading them as strings keeps
# "0001", "01" and "1" distinct (default CSV parsing would merge them into 1).
IDENTITY_COLUMNS = ("patient_id", "image_id", "acquisition_id", "reference_measurement_id")


def read_canonical_csv(path) -> pd.DataFrame:
    """Read a canonical-format CSV with identity columns kept as exact strings.

    Only the identity columns are forced to string; all other columns keep
    pandas' default type inference. Absent identity columns are ignored.
    """
    return pd.read_csv(path, dtype={column: "string" for column in IDENTITY_COLUMNS})


@dataclass(frozen=True)
class ColumnMapping:
    patient_id: str
    image_path: str
    target_value: str
    image_id: Optional[str] = None
    target_source: Optional[str] = None
    reference_method: Optional[str] = None
    reference_measurement_id: Optional[str] = None
    reference_type: Optional[str] = None
    target_time_delta_min: Optional[str] = None
    roi_type: Optional[str] = None
    device_model: Optional[str] = None
    illumination: Optional[str] = None
    acquisition_id: Optional[str] = None
    roi_x0: Optional[str] = None
    roi_y0: Optional[str] = None
    roi_x1: Optional[str] = None
    image_width: Optional[str] = None
    image_height: Optional[str] = None
    roi_y1: Optional[str] = None
    exposure_us: Optional[str] = None
    iso: Optional[str] = None
    white_balance_mode: Optional[str] = None
    working_distance_mm: Optional[str] = None
    incidence_angle_deg: Optional[str] = None
    image_format: Optional[str] = None
    bit_depth: Optional[str] = None
    raw_available: Optional[str] = None
