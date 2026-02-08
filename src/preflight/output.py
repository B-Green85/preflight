"""Format check results for human and machine consumption."""

from __future__ import annotations

import json
from typing import Any

from preflight.runner import CheckResults


def _human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if abs(n) < 1024:
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n_f = n / 1024
        n = int(n_f) if unit == "B" else n
        if unit != "B":
            return f"{n_f:.1f} {unit}"
    return f"{n / 1024:.1f} TB"


def _format_size(n: int) -> str:
    """Format bytes to a human-readable string."""
    if n < 1024:
        return f"{n} B"
    elif n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    elif n < 1024 * 1024 * 1024:
        return f"{n / (1024 * 1024):.1f} MB"
    else:
        return f"{n / (1024 * 1024 * 1024):.1f} GB"


def format_human(results: CheckResults) -> str:
    """Return a human-readable summary."""
    lines: list[str] = []
    lines.append("preflight check")
    lines.append("=" * 40)

    # Secrets
    lines.append("")
    if results.secret_findings:
        lines.append(f"FAIL  Secrets: {len(results.secret_findings)} potential secret(s) found")
        for f in results.secret_findings:
            lines.append(f"  {f.file}:{f.line_number}  {f.label}")
            lines.append(f"    {f.line_snippet}")
    else:
        lines.append("PASS  Secrets: no secrets detected")

    # Large files
    lines.append("")
    if results.large_file_findings:
        lines.append(f"FAIL  Large files: {len(results.large_file_findings)} file(s) exceed limit")
        for f in results.large_file_findings:
            lines.append(
                f"  {f.file}  {_format_size(f.size_bytes)} > {_format_size(f.limit_bytes)}"
            )
    else:
        lines.append("PASS  Large files: all files within size limit")

    # Hygiene
    lines.append("")
    if results.hygiene_findings:
        missing = ", ".join(f.missing_file for f in results.hygiene_findings)
        lines.append(f"FAIL  Repo hygiene: missing {missing}")
    else:
        lines.append("PASS  Repo hygiene: required files present")

    # Tests
    lines.append("")
    if not results.test_framework_detected:
        lines.append("WARN  Tests: no test framework detected")
    elif results.test_result is not None:
        if results.test_result.passed:
            lines.append(f"PASS  Tests: {results.test_result.framework} passed")
        else:
            lines.append(f"FAIL  Tests: {results.test_result.framework} failed")
            # Show last few lines of output
            output_lines = results.test_result.output.strip().splitlines()
            tail = output_lines[-10:] if len(output_lines) > 10 else output_lines
            for ol in tail:
                lines.append(f"  {ol}")

    # Overall
    lines.append("")
    lines.append("=" * 40)
    if results.passed:
        lines.append("RESULT: PASS")
    else:
        lines.append("RESULT: FAIL")

    return "\n".join(lines)


def format_json(results: CheckResults) -> str:
    """Return a JSON string with structured results."""
    data: dict[str, Any] = {
        "version": "0.1.0",
        "passed": results.passed,
        "checks": {
            "secrets": {
                "passed": len(results.secret_findings) == 0,
                "findings": [
                    {
                        "pattern_id": f.pattern_id,
                        "label": f.label,
                        "file": f.file,
                        "line": f.line_number,
                        "snippet": f.line_snippet,
                    }
                    for f in results.secret_findings
                ],
            },
            "large_files": {
                "passed": len(results.large_file_findings) == 0,
                "findings": [
                    {
                        "file": f.file,
                        "size_bytes": f.size_bytes,
                        "limit_bytes": f.limit_bytes,
                    }
                    for f in results.large_file_findings
                ],
            },
            "hygiene": {
                "passed": len(results.hygiene_findings) == 0,
                "missing_files": [f.missing_file for f in results.hygiene_findings],
            },
            "tests": _format_test_json(results),
        },
    }
    return json.dumps(data, indent=2, sort_keys=False)


def _format_test_json(results: CheckResults) -> dict[str, Any]:
    if not results.test_framework_detected:
        return {"detected": False, "passed": True, "warning": "no test framework detected"}
    assert results.test_result is not None
    return {
        "detected": True,
        "framework": results.test_result.framework,
        "command": results.test_result.command,
        "passed": results.test_result.passed,
    }
