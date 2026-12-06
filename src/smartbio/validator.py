import numpy as np
import pandas as pd

REQUIRED = {"patient_id","image_id","image_path","source_dataset","biomarker","target_value","target_unit"}
ALLOWED_BIOMARKERS = {"hemoglobin","bilirubin"}
EXPECTED_UNITS = {"hemoglobin":"g/dL","bilirubin":"mg/dL"}
# These labels are known exploratory modalities, not approved quantitative ROIs.
EXPLORATORY_ROIS = {"tongue", "fingertip"}

def validate_canonical(df, *, require_target_provenance=False, require_roi_provenance=False):
    errors, warnings = [], []
    missing = REQUIRED - set(df.columns)
    if missing:
        errors.append(f"Missing canonical columns: {sorted(missing)}")
        return {"valid": False,"errors":errors,"warnings":warnings}
    for c in ["patient_id","image_id","image_path","source_dataset","biomarker","target_unit"]:
        if df[c].isna().any(): errors.append(f"Missing values in {c}.")
        if df[c].astype(str).str.strip().eq("").any(): errors.append(f"Empty values in {c}.")
    boolean_targets = df["target_value"].map(
        lambda value: isinstance(value, (bool, np.bool_))
    )
    if boolean_targets.any():
        errors.append("Boolean target_value is not allowed.")

    target = pd.to_numeric(df["target_value"], errors="coerce")
    if target.isna().any():
        errors.append("Missing/non-numeric target_value.")
    if target.notna().any() and not np.isfinite(target.dropna().to_numpy(dtype=float)).all():
        errors.append("Non-finite target_value.")
    if not target.empty and (target < 0).any(): errors.append("Negative target_value.")
    bad = set(df["biomarker"].dropna().unique()) - ALLOWED_BIOMARKERS
    if bad: errors.append(f"Unknown biomarkers: {sorted(bad)}")
    for biomarker, unit in EXPECTED_UNITS.items():
        vals=df.loc[df["biomarker"]==biomarker,"target_unit"].dropna()
        if len(vals) and not set(vals.astype(str)) <= {unit}: errors.append(f"Unexpected unit for {biomarker}; expected {unit}.")

    if "roi_type" in df.columns:
        from .roi import TARGET_ROIS
        for biomarker, group in df.groupby("biomarker"):
            labels=group["roi_type"].dropna().astype(str).str.strip().str.lower()
            allowed = TARGET_ROIS.get(str(biomarker).lower(), set())
            exploratory = set(labels) & EXPLORATORY_ROIS
            unsupported = set(labels) - allowed - EXPLORATORY_ROIS
            if unsupported:
                errors.append(f"Invalid ROI labels for {biomarker}: {sorted(unsupported)}")
            if exploratory:
                message = (
                    f"Exploratory ROI labels for {biomarker} are not quantitatively approved: "
                    f"{sorted(exploratory)}"
                )
                if require_roi_provenance:
                    errors.append(message)
                else:
                    warnings.append(message)

    roi_cols=["roi_x0","roi_y0","roi_x1","roi_y1"]
    dimension_cols=["image_width","image_height"]
    if all(c in df.columns for c in roi_cols):
        roi_values=df[roi_cols].apply(pd.to_numeric,errors="coerce")
        if roi_values.isna().any(axis=1).any():
            warnings.append("Some records have incomplete ROI coordinates; feature extraction will fail closed for those records.")
        for c in roi_cols:
            if any(isinstance(v, (bool, np.bool_)) for v in df[c]):
                errors.append(f"Boolean ROI coordinate not allowed in {c}.")
            non_null = roi_values[c].dropna()
            if not non_null.empty and not np.isfinite(non_null.to_numpy(dtype=float)).all():
                errors.append(f"Non-finite ROI coordinate in {c}.")
            if not non_null.empty and not np.equal(
                non_null.to_numpy(dtype=float),
                np.floor(non_null.to_numpy(dtype=float)),
            ).all():
                errors.append(f"ROI coordinates and image dimensions must be finite integers in {c}.")
            if (non_null < 0).any():
                errors.append(f"Negative ROI coordinate in {c}.")
        if all(c in df.columns for c in dimension_cols):
            dims=df[dimension_cols].apply(pd.to_numeric,errors="coerce")
            for c in dimension_cols:
                if any(isinstance(v, (bool, np.bool_)) for v in df[c]):
                    errors.append(f"Boolean image dimension not allowed in {c}.")
                non_null = dims[c].dropna()
                if not non_null.empty:
                    values = non_null.to_numpy(dtype=float)
                    if not np.isfinite(values).all() or not np.equal(values, np.floor(values)).all():
                        errors.append(f"ROI coordinates and image dimensions must be finite integers in {c}.")
                    if (non_null <= 0).any():
                        errors.append(f"Image dimensions must be positive in {c}.")
            if dims.isna().any(axis=1).any():
                warnings.append("Some records lack image dimensions required for ROI geometry validation.")
            from .roi import (
                image_dimensions_from_values,
                roi_box_from_values,
                validate_roi_geometry,
            )
            for position in range(len(df)):
                row = df.iloc[position]
                idx = df.index[position]
                vals = roi_values.iloc[position]
                size = dims.iloc[position]
                if vals.isna().any() or size.isna().any():
                    continue

                try:
                    box = roi_box_from_values(*(row[c] for c in roi_cols))
                    width, height = image_dimensions_from_values(
                        row["image_width"], row["image_height"]
                    )
                except (TypeError, ValueError, OverflowError) as exc:
                    errors.append(
                        f"ROI coordinates and image dimensions must be finite integers at row {idx}: {exc}"
                    )
                    continue

                try:
                    validate_roi_geometry(box,image_width=width,image_height=height)
                except (TypeError,ValueError,OverflowError) as exc:
                    errors.append(f"Invalid ROI geometry at row {idx}: {exc}")
    if require_roi_provenance:
        required_roi = {"roi_type", "roi_x0", "roi_y0", "roi_x1", "roi_y1", "image_width", "image_height"}
        missing_roi = required_roi - set(df.columns)
        if missing_roi:
            errors.append(f"Missing ROI provenance columns: {sorted(missing_roi)}")
        else:
            roi_labels = df["roi_type"].astype("string").str.strip()
            if roi_labels.isna().any() or roi_labels.eq("").any():
                errors.append("Incomplete ROI provenance: roi_type is required for quantitative data.")
            roi_values = df[list(["roi_x0", "roi_y0", "roi_x1", "roi_y1"])].apply(pd.to_numeric, errors="coerce")
            dims = df[["image_width", "image_height"]].apply(pd.to_numeric, errors="coerce")
            if roi_values.isna().any().any() or dims.isna().any().any():
                errors.append("Incomplete ROI provenance: explicit ROI coordinates and image dimensions are required.")

    if require_target_provenance:
        from .target_provenance import validate_target_provenance_frame
        biomarkers=set(df["biomarker"].dropna().astype(str).str.lower())
        units=set(df["target_unit"].dropna().astype(str))
        if len(biomarkers)!=1 or len(units)!=1:
            errors.append("Strict target provenance validation requires one biomarker and one target unit per frame.")
        else:
            p=validate_target_provenance_frame(df,expected_biomarker=next(iter(biomarkers)),expected_unit=next(iter(units)),require_unique_reference_measurements=False)
            if not p["valid"]: errors.extend(p["errors"])
            warnings.extend(p["warnings"])
    return {"valid":not errors,"errors":errors,"warnings":warnings}
