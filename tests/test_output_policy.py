"""Tests for the local CLI output-path safety contract."""
from pathlib import Path
import subprocess

import pytest

from smartbio.output_policy import OutputPathError, validate_output_paths


def _init_repo(path: Path, gitignore: str = "") -> Path:
    path.mkdir(parents=True)
    subprocess.run(
        ["git", "init", "--quiet"],
        cwd=path,
        check=True,
        capture_output=True,
        text=True,
    )
    if gitignore:
        (path / ".gitignore").write_text(gitignore, encoding="utf-8")
    return path


def test_output_outside_git_worktree_is_allowed(tmp_path):
    target = tmp_path / "external reports" / "audit.json"

    checked = validate_output_paths([target], command="audit")

    assert checked == (target.resolve(),)
    assert not target.exists()


def test_unignored_output_inside_git_worktree_is_rejected(tmp_path):
    repo = _init_repo(tmp_path / "repo")
    target = repo / "reports" / "audit.json"

    with pytest.raises(OutputPathError, match="not git-ignored"):
        validate_output_paths([target], command="audit")

    assert not target.parent.exists()


def test_git_ignored_output_inside_git_worktree_is_allowed(tmp_path):
    repo = _init_repo(tmp_path / "repo", "outputs/\n")
    target = repo / "outputs" / "local" / "audit.json"

    checked = validate_output_paths([target], command="audit")

    assert checked == (target.resolve(),)
    assert not target.parent.exists()


def test_existing_file_is_never_overwritten(tmp_path):
    target = tmp_path / "existing.json"
    target.write_text("keep me", encoding="utf-8")

    with pytest.raises(OutputPathError, match="refusing to overwrite"):
        validate_output_paths([target], command="audit")

    assert target.read_text(encoding="utf-8") == "keep me"


def test_existing_directory_is_never_reused_as_output_root(tmp_path):
    target = tmp_path / "existing-report"
    target.mkdir()

    with pytest.raises(OutputPathError, match="refusing to overwrite"):
        validate_output_paths([target], command="audit")

    assert target.is_dir()


def test_all_targets_are_checked_and_duplicates_are_rejected(tmp_path):
    first = tmp_path / "one.json"
    with pytest.raises(OutputPathError, match="duplicate output target"):
        validate_output_paths([first, first], command="audit")


def test_all_outputs_are_validated_before_any_directory_is_created(tmp_path):
    repo = _init_repo(tmp_path / "repo", "outputs/\n")
    allowed = repo / "outputs" / "result.json"
    rejected = repo / "reports" / "result.json"

    with pytest.raises(OutputPathError, match="not git-ignored"):
        validate_output_paths([allowed, rejected], command="audit")

    assert not allowed.parent.exists()
    assert not rejected.parent.exists()


def test_git_missing_inside_worktree_fails_closed(tmp_path, monkeypatch):
    repo = _init_repo(tmp_path / "repo", "outputs/\n")
    target = repo / "outputs" / "audit.json"

    def missing_git(*args, **kwargs):
        raise FileNotFoundError("git executable not found")

    monkeypatch.setattr(subprocess, "run", missing_git)

    with pytest.raises(OutputPathError, match="Git is required"):
        validate_output_paths([target], command="audit")


def test_neojaundice_cli_rejects_unignored_outputs_before_reading_inputs(
    tmp_path, monkeypatch
):
    import sys

    from smartbio import cli

    repo = _init_repo(tmp_path / "repo")
    report = repo / "reports" / "audit.json"
    canonical = repo / "reports" / "canonical.csv"
    monkeypatch.chdir(repo)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "smartbio",
            "neojaundice-audit",
            "--csv",
            "missing-source.csv",
            "--images",
            "missing-images",
            "--output",
            str(report),
            "--canonical-output",
            str(canonical),
        ],
    )

    with pytest.raises(SystemExit, match="NEOJAUNDICE AUDIT OUTPUT REFUSED.*not git-ignored"):
        cli.main()

    assert not report.parent.exists()
    assert not canonical.parent.exists()


def test_neojaundice_cli_accepts_ignored_new_outputs_without_creating_them(
    tmp_path, monkeypatch
):
    import sys

    from smartbio import cli

    repo = _init_repo(tmp_path / "repo", "outputs/\n")
    report = repo / "outputs" / "local" / "audit.json"
    canonical = repo / "outputs" / "local" / "canonical.csv"
    monkeypatch.chdir(repo)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "smartbio",
            "neojaundice-audit",
            "--csv",
            "missing-source.csv",
            "--images",
            "missing-images",
            "--output",
            str(report),
            "--canonical-output",
            str(canonical),
        ],
    )

    with pytest.raises(FileNotFoundError):
        cli.main()

    assert not report.parent.exists()
    assert not canonical.parent.exists()



def test_raw_source_data_directory_is_never_an_output_target(tmp_path):
    repo = _init_repo(tmp_path / "repo", "data/raw/*\n")
    target = repo / "data" / "raw" / "generated-report.json"

    with pytest.raises(OutputPathError, match="data/raw is a read-only source-data directory"):
        validate_output_paths([target], command="audit")

    assert not target.parent.exists()


def test_content_split_refuses_existing_output_before_reading_metadata(
    tmp_path, monkeypatch
):
    import sys
    from smartbio import cli

    repo = _init_repo(tmp_path / "repo", "outputs/\n")
    output = repo / "outputs" / "local" / "neo_content"
    output.parent.mkdir(parents=True)
    existing = repo / "outputs" / "local" / "neo_content_train.csv"
    existing.write_text("preserve-me", encoding="utf-8")

    monkeypatch.chdir(repo)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "smartbio",
            "content-split",
            "--metadata",
            "missing-metadata.csv",
            "--output",
            str(output),
        ],
    )

    with pytest.raises(SystemExit, match="output already exists"):
        cli.main()

    assert existing.read_text(encoding="utf-8") == "preserve-me"


def test_content_split_refuses_non_ignored_output_before_reading_metadata(
    tmp_path, monkeypatch
):
    import sys
    from smartbio import cli

    repo = _init_repo(tmp_path / "repo")
    output = repo / "reports" / "neo_content"

    monkeypatch.chdir(repo)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "smartbio",
            "content-split",
            "--metadata",
            "missing-metadata.csv",
            "--output",
            str(output),
        ],
    )

    with pytest.raises(SystemExit, match="not git-ignored"):
        cli.main()

    assert not output.parent.exists()
