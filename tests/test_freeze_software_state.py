"""A freeze record must name committed code: untracked files count, and dirty records fail.

Uses a throwaway git repository and the SYNTHETIC demo generator in tmp_path.
"""
import shutil
import subprocess

import pandas as pd
import pytest

from smartbio import synthetic_demo
from smartbio.data_origin import SYNTHETIC, UNKNOWN
from smartbio.frozen_protocol import software_state_errors, validate_frozen_benchmark_record
from smartbio.synthetic_demo import (
    UncommittedSourceError, build_freeze_record, generate_synthetic_dataset, software_state,
)

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def _git(repo, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                    "-c", "commit.gpgsign=false", *args],
                   cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    (root / "code.py").write_text("x = 1\n", encoding="utf-8")
    (root / ".gitignore").write_text("outputs/\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "init")
    return root


@pytest.fixture
def partitions(tmp_path):
    canonical = generate_synthetic_dataset(tmp_path / "d")
    frame = pd.read_csv(canonical, dtype={"patient_id": "string"})
    patients = sorted(frame["patient_id"].unique())
    paths = {}
    for name, chosen in (("train", patients[:50]), ("calibration", patients[50:65]),
                         ("test", patients[65:])):
        paths[name] = tmp_path / f"{name}.csv"
        frame[frame["patient_id"].isin(chosen)].to_csv(paths[name], index=False)
    return canonical, paths


# --- software_state ----------------------------------------------------------------------

@needs_git
def test_clean_tree_is_clean(repo):
    state = software_state(repo)
    assert state["clean"] is True
    assert len(state["commit"]) == 40


@needs_git
def test_untracked_file_makes_the_tree_unclean(repo):
    (repo / "new_module.py").write_text("y = 2\n", encoding="utf-8")
    state = software_state(repo)
    assert state["clean"] is False
    assert state["untracked_files"] == 1 and state["modified_files"] == 0


@needs_git
def test_untracked_file_in_a_new_folder_is_counted_individually(repo):
    (repo / "pkg").mkdir()
    (repo / "pkg" / "a.py").write_text("", encoding="utf-8")
    (repo / "pkg" / "b.py").write_text("", encoding="utf-8")
    assert software_state(repo)["untracked_files"] == 2


@needs_git
def test_modified_file_makes_the_tree_unclean(repo):
    (repo / "code.py").write_text("x = 3\n", encoding="utf-8")
    state = software_state(repo)
    assert state["clean"] is False and state["modified_files"] == 1


@needs_git
def test_ignored_files_do_not_count(repo):
    (repo / "outputs").mkdir()
    (repo / "outputs" / "run.json").write_text("{}", encoding="utf-8")
    assert software_state(repo)["clean"] is True


def test_a_folder_outside_git_is_not_clean(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    state = software_state(tmp_path)
    assert state["commit"] is None and state["clean"] is False


# --- build_freeze_record ---------------------------------------------------------------

@needs_git
def test_freeze_is_refused_when_a_source_file_is_untracked(repo, partitions):
    canonical, paths = partitions
    (repo / "new_module.py").write_text("y = 2\n", encoding="utf-8")
    with pytest.raises(UncommittedSourceError, match="untracked"):
        build_freeze_record(canonical, paths, repo=repo, bootstrap=10, permutations=10)


@needs_git
def test_dirty_record_built_on_request_is_rejected_by_the_freeze_audit(repo, partitions):
    canonical, paths = partitions
    (repo / "new_module.py").write_text("y = 2\n", encoding="utf-8")
    record = build_freeze_record(canonical, paths, repo=repo, bootstrap=10, permutations=10,
                                 require_clean=False)
    assert record["software_tree_clean"] is False
    assert "UNCOMMITTED" in record["software_commit"]
    audit = validate_frozen_benchmark_record(record, canonical_path=canonical,
                                             partition_paths=paths)
    assert audit["valid"] is False
    assert any("uncommitted or untracked" in e for e in audit["errors"])


@needs_git
def test_clean_record_passes_and_names_the_head_commit(repo, partitions):
    canonical, paths = partitions
    record = build_freeze_record(canonical, paths, repo=repo, bootstrap=10, permutations=10)
    assert record["software_tree_clean"] is True
    assert record["software_commit"] == software_state(repo)["commit"]
    audit = validate_frozen_benchmark_record(record, canonical_path=canonical,
                                             partition_paths=paths)
    assert audit["valid"], audit["errors"]
    assert audit["data_origin"] == SYNTHETIC


# --- freeze-audit rule -------------------------------------------------------------------

@pytest.mark.parametrize("record, rejected", [
    ({"software_commit": "a" * 40}, False),
    ({"software_commit": "abc123"}, False),                       # records without markers: unchanged
    ({"software_commit": "a" * 40, "software_tree_clean": True}, False),
    ({"software_commit": "a" * 40, "software_tree_clean": False}, True),
    ({"software_commit": "a" * 40 + " (UNCOMMITTED: 1 modified, 0 untracked)"}, True),
    ({"software_commit": "unknown (not a git checkout)"}, True),
])
def test_software_state_errors(record, rejected):
    assert bool(software_state_errors(record)) is rejected


def test_freeze_audit_label_is_unknown_without_a_data_origin_column(tmp_path, partitions,
                                                                      monkeypatch):
    canonical, paths = partitions
    stripped = {}
    for name, path in {"canonical": canonical, **paths}.items():
        stripped[name] = tmp_path / f"stripped_{name}.csv"
        pd.read_csv(path, dtype={"patient_id": "string"}).drop(columns=["data_origin"]).to_csv(
            stripped[name], index=False)
    monkeypatch.setattr(synthetic_demo, "software_state", lambda repo: {
        "commit": "f" * 40, "clean": True, "modified_files": 0, "untracked_files": 0})
    parts = {k: v for k, v in stripped.items() if k != "canonical"}
    record = build_freeze_record(stripped["canonical"], parts, repo=tmp_path,
                                 bootstrap=10, permutations=10)
    audit = validate_frozen_benchmark_record(record, canonical_path=stripped["canonical"],
                                             partition_paths=parts)
    assert audit["valid"], audit["errors"]
    assert audit["data_origin"] == UNKNOWN
