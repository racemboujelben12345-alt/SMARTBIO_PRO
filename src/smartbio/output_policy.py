"""Fail-closed policy for CLI-generated output paths.

Output files are never allowed to overwrite existing paths. Outputs created
inside a Git worktree must be covered by a Git ignore rule so local artifacts
cannot be committed accidentally. Paths outside a worktree remain supported.
"""
from __future__ import annotations

from pathlib import Path
import subprocess
from typing import Iterable


class OutputPathError(ValueError):
    """Raised when a generated output path is unsafe or ambiguous."""


def _nearest_existing_directory(path: Path) -> Path:
    """Return the nearest existing directory above a not-yet-created target."""
    candidate = path.parent
    while not candidate.exists():
        if candidate == candidate.parent:
            raise OutputPathError(
                f"cannot find an existing parent directory for output {path}"
            )
        candidate = candidate.parent
    if not candidate.is_dir():
        raise OutputPathError(
            f"parent of output path is not a directory: {candidate}"
        )
    return candidate.resolve()


def _has_git_metadata(directory: Path) -> bool:
    return any((parent / ".git").exists() for parent in (directory, *directory.parents))


def _git_worktree_root(path: Path) -> Path | None:
    """Return the containing worktree root, or None when path is outside Git."""
    cwd = _nearest_existing_directory(path)
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        if _has_git_metadata(cwd):
            raise OutputPathError(
                "Git is required to verify output safety inside this repository."
            ) from exc
        return None

    if result.returncode == 128 and not _has_git_metadata(cwd):
        return None
    if result.returncode != 0:
        detail = result.stderr.strip() or f"git exited with status {result.returncode}"
        raise OutputPathError(f"could not determine Git worktree for output: {detail}")

    root_text = result.stdout.strip()
    if not root_text:
        raise OutputPathError("Git returned an empty worktree root.")
    root = Path(root_text).resolve()
    try:
        path.relative_to(root)
    except ValueError:
        return None
    return root


def validate_output_paths(
    paths: Iterable[str | Path],
    *,
    command: str,
) -> tuple[Path, ...]:
    """Validate all output targets before a command reads/writes expensive data.

    - Existing files, directories, and symlinks are rejected (no silent overwrite).
    - A target inside a Git worktree must match a Git ignore rule.
    - Targets outside a Git worktree are allowed.
    - All paths are checked before the caller creates any output.
    """
    prefix = f"{command.upper()} OUTPUT REFUSED"
    normalized: list[Path] = []
    seen: set[Path] = set()

    for value in paths:
        raw_target = Path(value)
        if raw_target.is_symlink():
            raise OutputPathError(
                f"{prefix}: symbolic-link output targets are not allowed: {raw_target}"
            )
        target = raw_target.resolve()
        if target in seen:
            raise OutputPathError(f"{prefix}: duplicate output target: {target}")
        seen.add(target)

        if target.exists() or target.is_symlink():
            raise OutputPathError(
                f"{prefix}: output already exists; refusing to overwrite: {target}"
            )

        root = _git_worktree_root(target)
        if root is not None:
            relative_path = target.relative_to(root)
            relative = relative_path.as_posix()
            if relative_path.parts[:2] == ("data", "raw"):
                raise OutputPathError(
                    f"{prefix}: data/raw is a read-only source-data directory; "
                    "write generated artifacts under outputs/local/ instead."
                )
            try:
                ignored = subprocess.run(
                    ["git", "check-ignore", "-q", "--", relative],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    check=False,
                )
            except OSError as exc:
                raise OutputPathError(
                    f"{prefix}: Git could not verify whether {target} is ignored."
                ) from exc

            if ignored.returncode == 1:
                raise OutputPathError(
                    f"{prefix}: {target} is inside the Git repository but is not "
                    "git-ignored. Use an ignored path such as outputs/local/."
                )
            if ignored.returncode != 0:
                detail = ignored.stderr.strip() or f"git exited with status {ignored.returncode}"
                raise OutputPathError(
                    f"{prefix}: Git could not verify the ignore rule for {target}: {detail}"
                )

        normalized.append(target)

    return tuple(normalized)
