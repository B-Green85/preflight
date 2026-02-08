"""Block staged files exceeding a size threshold."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from preflight.git import get_staged_file_size

DEFAULT_MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


@dataclass(frozen=True)
class LargeFileFinding:
    file: str
    size_bytes: int
    limit_bytes: int


def check_large_files(
    staged_files: list[str],
    max_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
    cwd: Path | None = None,
) -> list[LargeFileFinding]:
    """Return findings for any staged file exceeding *max_bytes*."""
    findings: list[LargeFileFinding] = []
    for path in sorted(staged_files):
        size = get_staged_file_size(path, cwd=cwd)
        if size > max_bytes:
            findings.append(
                LargeFileFinding(file=path, size_bytes=size, limit_bytes=max_bytes)
            )
    return findings
