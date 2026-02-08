"""Scan staged diff for common secret patterns."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Each pattern: (id, human label, compiled regex)
_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    (
        "aws_access_key",
        "AWS Access Key ID",
        re.compile(r"(?<![A-Z0-9])(AKIA[0-9A-Z]{16})(?![A-Z0-9])"),
    ),
    (
        "aws_secret_key",
        "AWS Secret Access Key",
        re.compile(
            r"""(?i)(?:aws_secret_access_key|aws_secret)[\s]*[=:]\s*['"]?([A-Za-z0-9/+=]{40})['"]?"""
        ),
    ),
    (
        "generic_api_key",
        "Generic API key assignment",
        re.compile(
            r"""(?i)(?:api_key|apikey|api_secret|secret_key)[\s]*[=:]\s*['"]([A-Za-z0-9_\-]{20,})['"]"""
        ),
    ),
    (
        "private_key",
        "Private key header",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    ),
    (
        "github_token",
        "GitHub token",
        re.compile(r"(?<![A-Za-z0-9_])gh[ps]_[A-Za-z0-9_]{36,}"),
    ),
]


@dataclass(frozen=True)
class SecretFinding:
    pattern_id: str
    label: str
    file: str
    line_number: int
    line_snippet: str


def scan_diff(diff_text: str) -> list[SecretFinding]:
    """Scan a unified diff for secrets. Returns findings sorted by (file, line)."""
    findings: list[SecretFinding] = []
    current_file: str | None = None
    line_number = 0

    for raw_line in diff_text.splitlines():
        # Track which file we're in
        if raw_line.startswith("+++ b/"):
            current_file = raw_line[6:]
            continue
        if raw_line.startswith("@@ "):
            # Parse hunk header: @@ -a,b +c,d @@
            match = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", raw_line)
            if match:
                line_number = int(match.group(1)) - 1
            continue
        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            line_number += 1
            added_content = raw_line[1:]
            if current_file is None:
                continue
            for pattern_id, label, regex in _PATTERNS:
                if regex.search(added_content):
                    snippet = added_content.strip()
                    if len(snippet) > 120:
                        snippet = snippet[:117] + "..."
                    findings.append(
                        SecretFinding(
                            pattern_id=pattern_id,
                            label=label,
                            file=current_file,
                            line_number=line_number,
                            line_snippet=snippet,
                        )
                    )
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            # Removed line — don't increment new-side line counter
            pass
        else:
            # Context line
            line_number += 1

    findings.sort(key=lambda f: (f.file, f.line_number, f.pattern_id))
    return findings
