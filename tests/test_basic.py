"""Tests for preflight v0.1 — all offline, no network."""

from __future__ import annotations

import json
import os
import subprocess
import textwrap
from pathlib import Path

import pytest

from preflight.checks.hygiene import check_hygiene
from preflight.checks.secrets import scan_diff
from preflight.cli import main


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _init_repo(tmp_path: Path) -> Path:
    """Create a minimal git repo with an initial commit."""
    subprocess.run(["git", "init", str(tmp_path)], capture_output=True, check=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.com"],
        cwd=tmp_path, capture_output=True, check=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"],
        cwd=tmp_path, capture_output=True, check=True,
    )
    # Initial empty commit so HEAD exists
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "init"],
        cwd=tmp_path, capture_output=True, check=True,
    )
    return tmp_path


def _stage_file(repo: Path, name: str, content: str) -> None:
    """Write a file and git-add it."""
    p = repo / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    subprocess.run(["git", "add", name], cwd=repo, capture_output=True, check=True)


# ---------------------------------------------------------------------------
# Secret scan
# ---------------------------------------------------------------------------

class TestSecretScan:
    def test_detects_aws_access_key(self):
        diff = textwrap.dedent("""\
            diff --git a/config.py b/config.py
            --- /dev/null
            +++ b/config.py
            @@ -0,0 +1,2 @@
            +# config
            +AWS_KEY = "AKIAIOSFODNN7EXAMPLE"
        """)
        findings = scan_diff(diff)
        assert len(findings) == 1
        assert findings[0].pattern_id == "aws_access_key"
        assert findings[0].file == "config.py"
        assert findings[0].line_number == 2

    def test_detects_private_key(self):
        diff = textwrap.dedent("""\
            diff --git a/key.pem b/key.pem
            --- /dev/null
            +++ b/key.pem
            @@ -0,0 +1 @@
            +-----BEGIN RSA PRIVATE KEY-----
        """)
        findings = scan_diff(diff)
        assert len(findings) == 1
        assert findings[0].pattern_id == "private_key"

    def test_detects_github_token(self):
        diff = textwrap.dedent("""\
            diff --git a/ci.sh b/ci.sh
            --- /dev/null
            +++ b/ci.sh
            @@ -0,0 +1 @@
            +export TOKEN=ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijkl
        """)
        findings = scan_diff(diff)
        assert any(f.pattern_id == "github_token" for f in findings)

    def test_detects_generic_api_key(self):
        diff = textwrap.dedent("""\
            diff --git a/settings.py b/settings.py
            --- /dev/null
            +++ b/settings.py
            @@ -0,0 +1 @@
            +api_key = "sk_live_abcdefghij1234567890"
        """)
        findings = scan_diff(diff)
        assert any(f.pattern_id == "generic_api_key" for f in findings)

    def test_clean_diff_has_no_findings(self):
        diff = textwrap.dedent("""\
            diff --git a/readme.md b/readme.md
            --- /dev/null
            +++ b/readme.md
            @@ -0,0 +1 @@
            +Hello world
        """)
        findings = scan_diff(diff)
        assert findings == []

    def test_ignores_removed_lines(self):
        diff = textwrap.dedent("""\
            diff --git a/config.py b/config.py
            --- a/config.py
            +++ b/config.py
            @@ -1,2 +1,1 @@
            -AWS_KEY = "AKIAIOSFODNN7EXAMPLE"
            +# key removed
        """)
        findings = scan_diff(diff)
        assert findings == []


# ---------------------------------------------------------------------------
# Hygiene
# ---------------------------------------------------------------------------

class TestHygiene:
    def test_both_present(self, tmp_path: Path):
        (tmp_path / "README.md").write_text("# hi")
        (tmp_path / "LICENSE").write_text("MIT")
        assert check_hygiene(tmp_path) == []

    def test_missing_readme(self, tmp_path: Path):
        (tmp_path / "LICENSE").write_text("MIT")
        findings = check_hygiene(tmp_path)
        assert len(findings) == 1
        assert findings[0].missing_file == "README.md"

    def test_missing_both(self, tmp_path: Path):
        findings = check_hygiene(tmp_path)
        assert len(findings) == 2


# ---------------------------------------------------------------------------
# CLI integration (uses real git repos in tmp dirs)
# ---------------------------------------------------------------------------

class TestCLI:
    def test_no_subcommand_exits_2(self):
        assert main([]) == 2

    def test_check_passes_clean_repo(self, tmp_path: Path, monkeypatch):
        repo = _init_repo(tmp_path)
        (repo / "README.md").write_text("# test")
        (repo / "LICENSE").write_text("MIT")
        _stage_file(repo, "hello.txt", "hello")
        monkeypatch.chdir(repo)
        assert main(["check"]) == 0

    def test_check_fails_on_secret(self, tmp_path: Path, monkeypatch):
        repo = _init_repo(tmp_path)
        (repo / "README.md").write_text("# test")
        (repo / "LICENSE").write_text("MIT")
        _stage_file(repo, "leak.py", 'key = "AKIAIOSFODNN7EXAMPLE"\n')
        monkeypatch.chdir(repo)
        assert main(["check"]) == 1

    def test_check_json_output(self, tmp_path: Path, monkeypatch, capsys):
        repo = _init_repo(tmp_path)
        (repo / "README.md").write_text("# test")
        (repo / "LICENSE").write_text("MIT")
        _stage_file(repo, "clean.txt", "nothing suspicious\n")
        monkeypatch.chdir(repo)
        rc = main(["check", "--json"])
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["passed"] is True
        assert rc == 0

    def test_check_fails_missing_hygiene(self, tmp_path: Path, monkeypatch):
        repo = _init_repo(tmp_path)
        _stage_file(repo, "hello.txt", "hi")
        monkeypatch.chdir(repo)
        assert main(["check"]) == 1

    def test_not_a_git_repo(self, tmp_path: Path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        assert main(["check"]) == 2

    def test_large_file_flag(self, tmp_path: Path, monkeypatch):
        repo = _init_repo(tmp_path)
        (repo / "README.md").write_text("# test")
        (repo / "LICENSE").write_text("MIT")
        _stage_file(repo, "big.bin", "x" * 100)
        monkeypatch.chdir(repo)
        # 100 bytes with a 50-byte limit should fail
        assert main(["check", "--max-file-size", "50"]) == 1
        # 100 bytes with a 200-byte limit should pass
        assert main(["check", "--max-file-size", "200"]) == 0
