from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

import pandas as pd
from PIL import Image, ImageTk


ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "data" / "canonical" / "neojaundice_metadata.csv"
OUTPUT = ROOT / "reports" / "neojaundice_manual_roi" / "annotations.json"
PATIENT_LIMIT = 12


def normalise_column(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def find_column(columns, aliases):
    lookup = {normalise_column(c): c for c in columns}
    for alias in aliases:
        if alias in lookup:
            return lookup[alias]
    return None


def resolve_image_path(value: str) -> Path | None:
    value = str(value).strip()
    if not value:
        return None

    value = value.replace("\\", "/")
    raw = Path(value)

    candidates = [
        raw,
        ROOT / raw,
        ROOT / "data" / "raw" / "neojaundice" / raw,
        ROOT / "data" / "raw" / "neojaundice" / "images" / raw.name,
    ]

    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate.resolve()
        except OSError:
            pass

    return None


def load_records():
    if not METADATA.is_file():
        raise FileNotFoundError(f"Metadata file not found:\n{METADATA}")

    df = pd.read_csv(METADATA, dtype=str, keep_default_na=False)

    patient_col = find_column(
        df.columns,
        [
            "patientid", "patientuuid", "participantid",
            "participantuuid", "subjectid", "subjectuuid",
        ],
    )
    path_col = find_column(
        df.columns,
        [
            "imagepath", "filepath", "relativepath", "path",
            "imagefile", "filename", "imagename", "file",
        ],
    )
    image_id_col = find_column(
        df.columns,
        ["imageid", "imagename", "filename", "imagefile", "recordid"],
    )

    if patient_col is None or path_col is None:
        raise ValueError(
            "Could not identify the patient ID and image path columns.\n"
            f"Available columns: {list(df.columns)}"
        )

    df[patient_col] = df[patient_col].astype(str).str.strip()
    df = df[df[patient_col] != ""].copy()

    patient_ids = list(dict.fromkeys(df[patient_col].tolist()))
    selected_patients = set(patient_ids[:PATIENT_LIMIT])
    selected = df[df[patient_col].isin(selected_patients)].copy()

    records = []
    missing = []

    for _, row in selected.iterrows():
        patient_id = str(row[patient_col]).strip()
        path_value = str(row[path_col]).strip()
        image_path = resolve_image_path(path_value)

        if image_path is None:
            missing.append((patient_id, path_value))
            continue

        image_id = (
            str(row[image_id_col]).strip()
            if image_id_col is not None
            else image_path.name
        )

        if not image_id:
            image_id = image_path.name

        try:
            relative_path = str(image_path.relative_to(ROOT))
        except ValueError:
            relative_path = str(image_path)

        records.append(
            {
                "patient_id": patient_id,
                "image_id": image_id,
                "image_path": image_path,
                "relative_image_path": relative_path,
                "annotation_key": f"{patient_id}::{image_id}",
            }
        )

    if missing:
        details = "\n".join(
            f"Patient {patient}: {path}" for patient, path in missing[:10]
        )
        raise FileNotFoundError(
            f"{len(missing)} selected image path(s) could not be resolved.\n"
            f"Examples:\n{details}"
        )

    if not records:
        raise ValueError("No images were selected from the metadata.")

    keys = [r["annotation_key"] for r in records]
    if len(keys) != len(set(keys)):
        raise ValueError(
            "Duplicate patient_id + image_id keys found. "
            "Please inspect the canonical metadata before annotation."
        )

    return records, patient_col, path_col


class ManualROIAnnotator:
    def __init__(self, records):
        self.records = records
        self.index = 0
        self.points = []
        self.dirty = False

        self.annotations = {}
        self.load_existing_annotations()

        self.root = tk.Tk()
        self.root.title("SMARTBIO_PRO — NeoJaundice Manual ROI Annotation")
        self.root.geometry("1250x900")
        self.root.minsize(1000, 700)

        self.image = None
        self.tk_image = None
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.display_width = 0
        self.display_height = 0

        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)
        self.root.after(200, self.load_current)

    def load_existing_annotations(self):
        if not OUTPUT.exists():
            return

        try:
            payload = json.loads(OUTPUT.read_text(encoding="utf-8"))
            for item in payload.get("annotations", []):
                key = item.get("annotation_key")
                if key:
                    self.annotations[key] = item
        except Exception as exc:
            raise RuntimeError(
                f"Could not read existing annotation file:\n{OUTPUT}\n{exc}"
            ) from exc

    def build_ui(self):
        header = ttk.Frame(self.root, padding=10)
        header.pack(fill="x")

        ttk.Label(
            header,
            text="NeoJaundice — Manual Skin-Aperture ROI",
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="w")

        self.info_var = tk.StringVar()
        ttk.Label(
            header,
            textvariable=self.info_var,
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(5, 0))

        self.status_var = tk.StringVar()
        ttk.Label(
            header,
            textvariable=self.status_var,
            foreground="#245b83",
        ).pack(anchor="w", pady=(3, 0))

        main = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        main.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            main,
            background="#20252b",
            highlightthickness=1,
            highlightbackground="#777777",
        )
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        side = ttk.Frame(main, padding=(12, 5))
        side.pack(side="right", fill="y")

        instructions = (
            "ANNOTATION INSTRUCTIONS\n\n"
            "Click 4 corners in clockwise order:\n"
            "1. Top-left\n"
            "2. Top-right\n"
            "3. Bottom-right\n"
            "4. Bottom-left\n\n"
            "Select the visible skin-aperture boundary only.\n"
            "Do NOT include the colour calibration chart.\n\n"
            "If the aperture boundary is unclear,\n"
            "use 'Review required' instead of guessing.\n\n"
            "Coordinates are saved in original-image pixels.\n"
            "This does not identify anatomical location."
        )
        ttk.Label(
            side,
            text=instructions,
            justify="left",
            wraplength=245,
        ).pack(anchor="w", pady=(0, 18))

        ttk.Button(
            side, text="Undo last point", command=self.undo_point
        ).pack(fill="x", pady=4)

        ttk.Button(
            side, text="Clear points", command=self.clear_points
        ).pack(fill="x", pady=4)

        ttk.Separator(side).pack(fill="x", pady=12)

        ttk.Button(
            side, text="Previous image", command=self.previous_image
        ).pack(fill="x", pady=4)

        ttk.Button(
            side,
            text="Review required & Next",
            command=self.mark_review_required,
        ).pack(fill="x", pady=4)

        ttk.Button(
            side,
            text="Save ROI & Next",
            command=self.save_roi_and_next,
        ).pack(fill="x", pady=4)

        ttk.Separator(side).pack(fill="x", pady=12)

        ttk.Button(
            side, text="Finish / Close", command=self.close_app
        ).pack(fill="x", pady=4)

        self.progress_var = tk.StringVar()
        ttk.Label(
            side, textvariable=self.progress_var, justify="left"
        ).pack(anchor="w", pady=(18, 0))

    def current_record(self):
        return self.records[self.index]

    def load_current(self):
        record = self.current_record()
        key = record["annotation_key"]

        self.points = []
        self.dirty = False

        previous = self.annotations.get(key)
        if previous:
            self.points = [
                (float(p[0]), float(p[1]))
                for p in previous.get("points_xy", [])
            ]

        self.image = Image.open(record["image_path"]).convert("RGB")
        width, height = self.image.size

        self.info_var.set(
            f"Image {self.index + 1}/{len(self.records)}"
            f"   |   Patient: {record['patient_id']}"
            f"   |   Image: {record['image_id']}"
            f"   |   Size: {width} × {height}"
        )

        previous_status = previous.get("status", "not annotated") if previous else "not annotated"
        self.status_var.set(f"Existing annotation status: {previous_status}")

        self.render_image()
        self.update_progress()

    def render_image(self):
        self.canvas.delete("all")
        self.canvas.update_idletasks()

        canvas_width = max(self.canvas.winfo_width(), 600)
        canvas_height = max(self.canvas.winfo_height(), 450)
        image_width, image_height = self.image.size

        self.scale = min(
            (canvas_width - 24) / image_width,
            (canvas_height - 24) / image_height,
        )

        self.display_width = max(1, int(image_width * self.scale))
        self.display_height = max(1, int(image_height * self.scale))
        self.offset_x = (canvas_width - self.display_width) // 2
        self.offset_y = (canvas_height - self.display_height) // 2

        resampling = (
            Image.Resampling.LANCZOS
            if hasattr(Image, "Resampling")
            else Image.LANCZOS
        )
        display_image = self.image.resize(
            (self.display_width, self.display_height), resampling
        )
        self.tk_image = ImageTk.PhotoImage(display_image)

        self.canvas.create_image(
            self.offset_x,
            self.offset_y,
            anchor="nw",
            image=self.tk_image,
        )

        self.draw_points()

    def draw_points(self):
        self.canvas.delete("annotation")

        display_points = []
        for x, y in self.points:
            px = self.offset_x + x * self.scale
            py = self.offset_y + y * self.scale
            display_points.append((px, py))

        for i, (px, py) in enumerate(display_points):
            self.canvas.create_oval(
                px - 5, py - 5, px + 5, py + 5,
                fill="#ff3030",
                outline="white",
                width=2,
                tags="annotation",
            )
            self.canvas.create_text(
                px + 13, py - 13,
                text=str(i + 1),
                fill="white",
                font=("Segoe UI", 12, "bold"),
                tags="annotation",
            )

        if len(display_points) >= 2:
            coords = []
            for px, py in display_points:
                coords.extend([px, py])

            if len(display_points) == 4:
                coords.extend(display_points[0])

            self.canvas.create_line(
                *coords,
                fill="#00e5ff",
                width=2,
                tags="annotation",
            )

    def on_canvas_click(self, event):
        if len(self.points) >= 4:
            self.status_var.set(
                "Four points already selected. Save, undo, or clear them."
            )
            return

        x = (event.x - self.offset_x) / self.scale
        y = (event.y - self.offset_y) / self.scale
        width, height = self.image.size

        if not (0 <= x < width and 0 <= y < height):
            return

        self.points.append((round(x), round(y)))
        self.dirty = True
        self.draw_points()
        self.status_var.set(
            f"Selected {len(self.points)}/4 corners. "
            "Click in clockwise order."
        )

    def undo_point(self):
        if self.points:
            self.points.pop()
            self.dirty = True
            self.draw_points()
            self.status_var.set(
                f"Selected {len(self.points)}/4 corners."
            )

    def clear_points(self):
        if self.points:
            self.points = []
            self.dirty = True
            self.draw_points()
            self.status_var.set("Points cleared. Start again or mark for review.")

    def validate_polygon(self):
        if len(self.points) != 4:
            return False, "Exactly four corners are required."

        area_twice = 0
        for i in range(4):
            x1, y1 = self.points[i]
            x2, y2 = self.points[(i + 1) % 4]
            area_twice += x1 * y2 - x2 * y1

        # With image coordinates (y increases downward), clockwise order
        # produces a positive signed area.
        if area_twice <= 200:
            return False, (
                "The polygon is too small or the points are not clockwise.\n"
                "Use top-left → top-right → bottom-right → bottom-left."
            )

        cross_products = []
        for i in range(4):
            a = self.points[i]
            b = self.points[(i + 1) % 4]
            c = self.points[(i + 2) % 4]
            cross = (
                (b[0] - a[0]) * (c[1] - b[1])
                - (b[1] - a[1]) * (c[0] - b[0])
            )
            cross_products.append(cross)

        if any(v <= 0 for v in cross_products):
            return False, (
                "The four points do not form a clockwise convex quadrilateral.\n"
                "Please clear and select the corners again."
            )

        return True, ""

    def persist(self, status: str, review_note: str = ""):
        record = self.current_record()
        width, height = self.image.size
        points = [[int(x), int(y)] for x, y in self.points]

        bbox = None
        if len(points) == 4:
            xs = [p[0] for p in points]
            ys = [p[1] for p in points]
            bbox = [min(xs), min(ys), max(xs), max(ys)]

        self.annotations[record["annotation_key"]] = {
            "annotation_key": record["annotation_key"],
            "patient_id": record["patient_id"],
            "image_id": record["image_id"],
            "image_path": record["relative_image_path"],
            "image_width": width,
            "image_height": height,
            "roi_type": "skin_aperture_image_space",
            "annotation_method": "manual_four_corner_polygon",
            "coordinate_system": "original_image_pixels_xy",
            "point_order": "clockwise_from_top_left",
            "points_xy": points,
            "bbox_xyxy": bbox,
            "status": status,
            "review_note": review_note,
            "updated_at": datetime.now().astimezone().isoformat(),
        }

        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": 1,
            "project": "SMARTBIO_PRO",
            "dataset": "NeoJaundice",
            "purpose": (
                "Manual image-space skin-aperture ROI annotations. "
                "Not anatomical-site labels and not clinical validation."
            ),
            "source_metadata": str(METADATA.relative_to(ROOT)),
            "annotations": list(self.annotations.values()),
        }

        temp_path = OUTPUT.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temp_path.replace(OUTPUT)
        self.dirty = False
        self.update_progress()

    def save_roi_and_next(self):
        valid, reason = self.validate_polygon()
        if not valid:
            messagebox.showwarning("ROI not saved", reason)
            return

        self.persist("annotated")
        self.status_var.set("ROI saved.")
        self.next_image()

    def mark_review_required(self):
        self.persist(
            "review_required",
            "Aperture boundary unclear or annotation requires expert review.",
        )
        self.next_image()

    def previous_image(self):
        if self.index == 0:
            self.status_var.set("This is the first image.")
            return

        if self.dirty:
            self.persist("in_progress")

        self.index -= 1
        self.load_current()

    def next_image(self):
        if self.index >= len(self.records) - 1:
            self.show_completion()
            return

        self.index += 1
        self.load_current()

    def update_progress(self):
        statuses = [a.get("status") for a in self.annotations.values()]
        annotated = statuses.count("annotated")
        review = statuses.count("review_required")
        in_progress = statuses.count("in_progress")

        self.progress_var.set(
            f"Saved annotations: {annotated}\n"
            f"Review required: {review}\n"
            f"In progress: {in_progress}\n"
            f"Output:\n{OUTPUT.relative_to(ROOT)}"
        )

    def show_completion(self):
        annotated = sum(
            1 for a in self.annotations.values()
            if a.get("status") == "annotated"
        )
        review = sum(
            1 for a in self.annotations.values()
            if a.get("status") == "review_required"
        )
        messagebox.showinfo(
            "Annotation subset reached",
            f"Subset complete.\n\n"
            f"Annotated: {annotated}\n"
            f"Review required: {review}\n\n"
            f"Saved file:\n{OUTPUT}",
        )
        self.root.destroy()

    def close_app(self):
        if self.dirty:
            self.persist("in_progress")
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    try:
        records, patient_col, path_col = load_records()
        patients = len({r["patient_id"] for r in records})

        print(f"Selected images: {len(records)}")
        print(f"Selected patients: {patients}")
        print(f"Patient column: {patient_col}")
        print(f"Image path column: {path_col}")
        print(f"Output: {OUTPUT}")

        app = ManualROIAnnotator(records)
        app.run()

    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
