"""Repo hygiene: check for required files at the repo root."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

_REQUIRED_FILES = ["README.md", "LICENSE"]


@dataclass(frozen=True)
class HygieneFinding:
    missing_file: str


def check_hygiene(repo_root: Path) -> list[HygieneFinding]:
    """Return a finding for each required file that is missing."""
    findings: list[HygieneFinding] = []
    for name in sorted(_REQUIRED_FILES):
        if not (repo_root / name).exists():
            findings.append(HygieneFinding(missing_file=name))
    return findings
