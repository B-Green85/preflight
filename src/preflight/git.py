"""Minimal git helpers — only reads staged state, never mutates the repo."""

from __future__ import annotations

import subprocess
from pathlib import Path


class GitError(Exception):
    """Raised when git is unavailable or the working directory is not a repo."""


def _run_git(*args: str, cwd: Path | None = None) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=30,
        )
    except FileNotFoundError:
        raise GitError("git is not installed or not on PATH")
    except subprocess.TimeoutExpired:
        raise GitError("git command timed out")

    if result.returncode != 0:
        stderr = result.stderr.strip()
        raise GitError(stderr or f"git {args[0]} failed (exit {result.returncode})")

    return result.stdout


def get_repo_root(cwd: Path | None = None) -> Path:
    """Return the repository root as an absolute Path."""
    out = _run_git("rev-parse", "--show-toplevel", cwd=cwd)
    return Path(out.strip())


def get_staged_files(cwd: Path | None = None) -> list[str]:
    """Return a sorted list of staged file paths (relative to repo root)."""
    out = _run_git("diff", "--cached", "--name-only", "--diff-filter=ACMR", cwd=cwd)
    files = [f for f in out.splitlines() if f.strip()]
    return sorted(files)


def get_staged_diff(cwd: Path | None = None) -> str:
    """Return the full staged diff."""
    return _run_git("diff", "--cached", cwd=cwd)


def get_staged_file_size(path: str, cwd: Path | None = None) -> int:
    """Return the size in bytes of a staged file (blob in the index)."""
    out = _run_git("ls-files", "--stage", path, cwd=cwd)
    # output format: <mode> <object> <stage>\t<path>
    parts = out.split()
    if len(parts) < 2:
        return 0
    blob_hash = parts[1]
    size_out = _run_git("cat-file", "-s", blob_hash, cwd=cwd)
    return int(size_out.strip())
