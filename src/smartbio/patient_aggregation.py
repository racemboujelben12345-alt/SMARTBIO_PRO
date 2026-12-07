"""Patient-level aggregation of image-level predictions.

Images of one patient share one reference target: their residuals are not
independent. Metrics and conformal calibration treat each image as an
independent observation unless the predictions are first reduced to one value
per patient. This module performs that reduction with one fixed, pre-declared
rule (the mean of the patient's image predictions) and refuses, rather than
guesses, when the patient is not a valid analysis unit.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
import pandas as pd

AGGREGATION_RULE = "mean_of_image_predictions_per_patient"
TARGET_TOLERANCE = 1e-9


@dataclass(frozen=True)
class PatientAggregate:
    patient_ids: tuple[str, ...]
    y_true: np.ndarray
    y_pred: np.ndarray
    n_images: np.ndarray
    rule: str = AGGREGATION_RULE

    @property
    def n_patients(self) -> int:
        return len(self.patient_ids)


def aggregate_by_patient(y_true, y_pred, patient_ids: Sequence) -> PatientAggregate:
    """Reduce image-level predictions to one prediction per patient.

    Refuses when inputs are misaligned or non-finite, when a patient ID is
    missing or blank, or when the reference target varies within a patient:
    then the patient is not a single measurement unit and no aggregation rule
    is assumed. Patient IDs are compared as exact strings ("0001" != "1").
    """
    y = np.asarray(y_true, dtype=float).reshape(-1)
    p = np.asarray(y_pred, dtype=float).reshape(-1)
    ids = list(np.asarray(patient_ids, dtype=object).reshape(-1))
    if y.size == 0 or y.shape != p.shape or len(ids) != y.size:
        raise ValueError("y_true, y_pred and patient_ids must be non-empty and aligned.")
    if not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("y_true and y_pred must contain only finite values.")
    if any(i is None or (isinstance(i, float) and np.isnan(i)) or str(i).strip() == "" for i in ids):
        raise ValueError("patient_ids must contain valid identifiers.")

    frame = pd.DataFrame({"patient": [str(i) for i in ids], "y": y, "p": p})
    grouped = frame.groupby("patient", sort=True)
    spread = grouped["y"].max() - grouped["y"].min()
    varying = int((spread > TARGET_TOLERANCE).sum())
    if varying:
        raise ValueError(
            f"{varying} patient(s) have more than one reference target value; the "
            "patient is not a single measurement unit, so no patient-level "
            "aggregation is assumed."
        )
    return PatientAggregate(
        patient_ids=tuple(grouped.size().index),
        y_true=grouped["y"].first().to_numpy(dtype=float),
        y_pred=grouped["p"].mean().to_numpy(dtype=float),
        n_images=grouped.size().to_numpy(dtype=int),
    )
