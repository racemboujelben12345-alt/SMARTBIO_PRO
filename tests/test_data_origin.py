"""data_origin labels: derived from the input rows, never claimed for mixed or unknown data.

Everything here uses generated frames or the SYNTHETIC demo generator in tmp_path.
"""
import json
import sys

import pandas as pd
import pytest

from smartbio import cli
from smartbio.data_origin import (
    MIXED, SYNTHETIC, UNKNOWN, summarize_data_origin, summarize_data_origin_sources,
)
from smartbio.scientific_experiment import ScientificExperimentReport
from smartbio.synthetic_demo import generate_synthetic_dataset


def _frame(values):
    return pd.DataFrame({"patient_id": [f"P{i}" for i in range(len(values))], "data_origin": values})


# --- the rule ------------------------------------------------------------------------

def test_all_rows_synthetic_gives_synthetic():
    result = summarize_data_origin(_frame(["SYNTHETIC"] * 4))
    assert result["data_origin"] == SYNTHETIC
    assert result["data_origin_detail"]["counts"] == {"SYNTHETIC": 4}


def test_case_and_spaces_are_normalised():
    assert summarize_data_origin(_frame([" synthetic", "SYNTHETIC "]))["data_origin"] == SYNTHETIC


@pytest.mark.parametrize("values", [
    ["SYNTHETIC", "REAL"],
    ["SYNTHETIC", None],
    ["SYNTHETIC", ""],
    ["SYNTHETIC", "  "],
])
def test_mixed_or_partly_missing_origin_is_never_synthetic(values):
    result = summarize_data_origin(_frame(values))
    assert result["data_origin"] == MIXED
    assert result["data_origin"] != SYNTHETIC


@pytest.mark.parametrize("frame", [
    pd.DataFrame({"patient_id": ["P1", "P2"]}),          # no column
    _frame([None, None]),                                  # column, no value
    _frame([]),                                            # no rows
])
def test_absent_origin_is_unknown(frame):
    assert summarize_data_origin(frame)["data_origin"] == UNKNOWN


def test_column_missing_in_one_of_several_frames_is_mixed():
    with_column = _frame(["SYNTHETIC"] * 2)
    without = pd.DataFrame({"patient_id": ["P9"]})
    result = summarize_data_origin([with_column, without])
    assert result["data_origin"] == MIXED
    assert result["data_origin_detail"]["column_present"] is False


def test_sources_disagreeing_give_mixed_and_keep_per_source_counts():
    result = summarize_data_origin_sources({
        "canonical": _frame(["SYNTHETIC"] * 3), "test": _frame(["REAL"]),
    })
    assert result["data_origin"] == MIXED
    assert result["data_origin_detail"]["sources"]["canonical"]["counts"] == {"SYNTHETIC": 3}


def test_an_unread_source_prevents_a_single_label():
    result = summarize_data_origin_sources({"canonical": None, "train": _frame(["SYNTHETIC"])})
    assert result["data_origin"] == MIXED
    assert result["data_origin_detail"]["sources"]["canonical"] == {"read": False}
    assert summarize_data_origin_sources({"canonical": None})["data_origin"] == UNKNOWN


def test_homogeneous_non_synthetic_value_is_reported_as_is():
    assert summarize_data_origin(_frame(["real", "REAL"]))["data_origin"] == "REAL"


@pytest.mark.parametrize("sources, expected", [
    # every source read, every row the same value
    ({"canonical": _frame(["SYNTHETIC"] * 2), "train": _frame(["SYNTHETIC"])}, SYNTHETIC),
    # one readable source lacks the column
    ({"canonical": _frame(["SYNTHETIC"]), "train": pd.DataFrame({"patient_id": ["P1"]})}, MIXED),
    # one readable source has a row without a value
    ({"canonical": _frame(["SYNTHETIC"]), "train": _frame([None])}, MIXED),
    # every readable source synthetic, but one source unread
    ({"canonical": _frame(["SYNTHETIC"]), "train": _frame(["SYNTHETIC"]), "test": None}, MIXED),
    # unread sources only, or unread plus sources that say nothing
    ({"canonical": None, "train": None}, UNKNOWN),
    ({"canonical": None, "train": _frame([])}, UNKNOWN),
    ({"canonical": None, "train": pd.DataFrame({"patient_id": ["P1"]})}, UNKNOWN),
    # no source at all
    ({}, UNKNOWN),
])
def test_sources_rule(sources, expected):
    assert summarize_data_origin_sources(sources)["data_origin"] == expected


@pytest.mark.parametrize("unread", ["canonical", "train", "calibration", "test"])
def test_an_unreadable_source_is_never_concluded_synthetic(unread):
    sources = {name: _frame(["SYNTHETIC"] * 3) for name in ("canonical", "train", "calibration", "test")}
    sources[unread] = None
    result = summarize_data_origin_sources(sources)
    assert result["data_origin"] != SYNTHETIC
    assert result["data_origin_detail"]["sources"][unread] == {"read": False}


def test_source_detail_counts_each_source_separately():
    result = summarize_data_origin_sources({"canonical": _frame(["SYNTHETIC"] * 4),
                                            "train": _frame(["SYNTHETIC"] * 3)})
    sources = result["data_origin_detail"]["sources"]
    assert sources["canonical"]["rows"] == 4 and sources["train"]["rows"] == 3


def test_module_defines_each_function_once_and_no_leftover():
    """Guards against edit leftovers: Python silently keeps the last duplicate def."""
    import ast
    import smartbio.data_origin as module
    from pathlib import Path
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert sorted(names) == ["_counts", "_label", "summarize_data_origin",
                             "summarize_data_origin_sources"]
    assert len(names) == len(set(names))


def test_report_without_derived_origin_says_unknown():
    report = ScientificExperimentReport(
        manifest_hash="0" * 64, dataset="d", dataset_version="1", biomarker="bilirubin",
        unit="mg/dL", model="ridge", feature_columns=("f",), n_train=1, n_calibration=1,
        n_test=1, n_test_patients=1, test_metrics={}, uncertainty={}, abstained_test=0,
        max_interval_width=None)
    assert report.to_dict()["data_origin"] == UNKNOWN


# --- audit CLI: the label is added, nothing else changes -----------------------------

def _audit(monkeypatch, root, csv_name, out_name):
    monkeypatch.chdir(root)
    monkeypatch.setattr(sys, "argv", ["smartbio", "audit", "--metadata", csv_name,
                                      "--output", out_name])
    cli.main()
    return json.loads((root / out_name / "FINAL_DATA_AUDIT.json").read_text(encoding="utf-8"))


def test_audit_label_follows_the_rows_and_leaves_every_check_unchanged(tmp_path, monkeypatch):
    root = tmp_path / "d"
    canonical = generate_synthetic_dataset(root, n_patients=60, images_per_patient=1)
    frame = pd.read_csv(canonical)
    frame.drop(columns=["data_origin"]).to_csv(root / "no_origin.csv", index=False)
    mixed = frame.copy()
    mixed.loc[0, "data_origin"] = "REAL"
    mixed.to_csv(root / "mixed.csv", index=False)

    synthetic = _audit(monkeypatch, root, "canonical.csv", "a1")
    unknown = _audit(monkeypatch, root, "no_origin.csv", "a2")
    mixed_report = _audit(monkeypatch, root, "mixed.csv", "a3")

    assert synthetic["data_origin"] == SYNTHETIC
    assert synthetic["data_origin_detail"]["counts"] == {"SYNTHETIC": 60}
    assert unknown["data_origin"] == UNKNOWN
    assert mixed_report["data_origin"] == MIXED

    def without_label(report):
        return {k: v for k, v in report.items() if not k.startswith("data_origin")}
    assert without_label(synthetic) == without_label(unknown) == without_label(mixed_report)
