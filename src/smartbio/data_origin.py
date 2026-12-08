"""Provenance label of a dataset, derived only from its rows' ``data_origin`` column.

The label is never asserted by the caller: it summarises the values the input
rows actually carry, so a report written from those rows says what they are.

* every row carries the same non-empty value -> that value (upper case),
  for example ``SYNTHETIC``;
* rows carry two or more different values, or some rows carry a value and
  others none -> ``MIXED``;
* the column is absent, the input is empty, or no row carries a value ->
  ``UNKNOWN``.

``MIXED`` and ``UNKNOWN`` never claim that the data are synthetic (or real).
The summary changes no threshold, gate or result: it is a label only.
"""
from __future__ import annotations

from typing import Iterable, Mapping

import pandas as pd

COLUMN = "data_origin"
SYNTHETIC = "SYNTHETIC"
MIXED = "MIXED"
UNKNOWN = "UNKNOWN"
MISSING_KEY = "<missing>"
RULE = (
    "Derived from the input rows' data_origin column: one shared value -> that "
    "value; several values or some rows without one -> MIXED; no column or no "
    "value -> UNKNOWN. A label only: no check, gate or result depends on it."
)


def _counts(frames: list[pd.DataFrame]) -> tuple[int, bool, dict[str, int]]:
    rows = int(sum(len(frame) for frame in frames))
    column_present = bool(frames) and all(COLUMN in frame.columns for frame in frames)
    counts: dict[str, int] = {}
    for frame in frames:
        if COLUMN in frame.columns:
            values = frame[COLUMN].astype("string").str.strip().str.upper()
            values = values.mask(values.eq("")).fillna(MISSING_KEY)
        else:
            values = pd.Series([MISSING_KEY] * len(frame), dtype="string")
        for value, n in values.value_counts(sort=False).items():
            counts[str(value)] = counts.get(str(value), 0) + int(n)
    return rows, column_present, dict(sorted(counts.items()))


def _label(counts: Mapping[str, int], *, unread_sources: int = 0) -> str:
    """The rule of the module docstring; an unread source counts as unknown rows."""
    present = [k for k in counts if k != MISSING_KEY]
    if not present:
        return UNKNOWN
    if len(present) == 1 and MISSING_KEY not in counts and not unread_sources:
        return present[0]
    return MIXED


def summarize_data_origin(frames: pd.DataFrame | Iterable[pd.DataFrame]) -> dict[str, object]:
    """Return ``{"data_origin": label, "data_origin_detail": {...}}`` for the rows given."""
    frames = [frames] if isinstance(frames, pd.DataFrame) else list(frames)
    rows, column_present, counts = _counts(frames)
    return {
        "data_origin": _label(counts),
        "data_origin_detail": {
            "rows": rows,
            "column_present": column_present,
            "counts": counts,
            "rule": RULE,
        },
    }


def summarize_data_origin_sources(
    sources: Mapping[str, pd.DataFrame | None],
) -> dict[str, object]:
    """Label over several named inputs, for example a table and its partitions.

    The label is computed over all rows together, so any disagreement between
    inputs gives ``MIXED``. An input given as ``None`` could not be read: its
    origin is unknown, so the label cannot be a single value (``MIXED`` if
    other inputs carry values, ``UNKNOWN`` otherwise). The detail keeps one
    count per input, so a row present in two inputs is counted once per input.
    """
    readable = [frame for frame in sources.values() if frame is not None]
    _, _, counts = _counts(readable)
    unread_sources = sum(1 for frame in sources.values() if frame is None)
    detail: dict[str, object] = {}
    for name, frame in sources.items():
        if frame is None:
            detail[name] = {"read": False}
            continue
        n, present, c = _counts([frame])
        detail[name] = {"rows": n, "column_present": present, "counts": c}
    return {
        "data_origin": _label(counts, unread_sources=unread_sources),
        "data_origin_detail": {"sources": detail, "rule": RULE},
    }
