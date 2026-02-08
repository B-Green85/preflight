"""Detect and run the project's test suite."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TestRunResult:
    framework: str
    command: list[str]
    passed: bool
    output: str


def _detect_framework(repo_root: Path) -> tuple[str, list[str]] | None:
    """Return (framework_name, command) or None if nothing detected."""
    # Python / pytest
    pyproject = repo_root / "pyproject.toml"
    setup_cfg = repo_root / "setup.cfg"
    if pyproject.exists() or setup_cfg.exists():
        # Check if pytest is importable
        try:
            result = subprocess.run(
                ["python3", "-c", "import pytest"],
                capture_output=True,
                cwd=repo_root,
                timeout=10,
            )
            if result.returncode == 0:
                return ("pytest", ["python3", "-m", "pytest"])
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

    # Node / npm
    if (repo_root / "package.json").exists():
        return ("npm", ["npm", "test"])

    # Go
    if (repo_root / "go.mod").exists():
        return ("go", ["go", "test", "./..."])

    return None


def run_tests(repo_root: Path) -> TestRunResult | None:
    """Detect and run tests. Returns None when no framework is detected."""
    detected = _detect_framework(repo_root)
    if detected is None:
        return None

    framework, command = detected
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            cwd=repo_root,
            timeout=300,
        )
    except FileNotFoundError:
        return TestRunResult(
            framework=framework,
            command=command,
            passed=False,
            output=f"{command[0]} not found on PATH",
        )
    except subprocess.TimeoutExpired:
        return TestRunResult(
            framework=framework,
            command=command,
            passed=False,
            output="Test run timed out (300s)",
        )

    output = (result.stdout + "\n" + result.stderr).strip()
    return TestRunResult(
        framework=framework,
        command=command,
        passed=result.returncode == 0,
        output=output,
    )
