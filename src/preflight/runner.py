"""Orchestrate all checks and collect results."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from preflight.checks.hygiene import HygieneFinding, check_hygiene
from preflight.checks.large_files import LargeFileFinding, check_large_files
from preflight.checks.secrets import SecretFinding, scan_diff
from preflight.checks.test_runner import TestRunResult, run_tests
from preflight.git import get_repo_root, get_staged_diff, get_staged_files


@dataclass
class CheckResults:
    secret_findings: list[SecretFinding] = field(default_factory=list)
    large_file_findings: list[LargeFileFinding] = field(default_factory=list)
    hygiene_findings: list[HygieneFinding] = field(default_factory=list)
    test_result: TestRunResult | None = None
    test_framework_detected: bool = False

    @property
    def passed(self) -> bool:
        if self.secret_findings:
            return False
        if self.large_file_findings:
            return False
        if self.hygiene_findings:
            return False
        if self.test_result is not None and not self.test_result.passed:
            return False
        return True


def run_all_checks(
    max_file_size: int | None = None,
    cwd: Path | None = None,
) -> CheckResults:
    """Run every check and return aggregated results."""
    repo_root = get_repo_root(cwd=cwd)
    staged_files = get_staged_files(cwd=cwd)
    diff_text = get_staged_diff(cwd=cwd)

    results = CheckResults()

    # 1. Secret scan
    results.secret_findings = scan_diff(diff_text)

    # 2. Large files
    kwargs: dict = {"staged_files": staged_files, "cwd": cwd}
    if max_file_size is not None:
        kwargs["max_bytes"] = max_file_size
    results.large_file_findings = check_large_files(**kwargs)

    # 3. Repo hygiene
    results.hygiene_findings = check_hygiene(repo_root)

    # 4. Test runner
    test_result = run_tests(repo_root)
    if test_result is not None:
        results.test_framework_detected = True
        results.test_result = test_result
    else:
        results.test_framework_detected = False

    return results
