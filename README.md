# preflight

# preflight

preflight is a local CLI tool that runs deterministic sanity checks on **staged git changes** before they are committed or reviewed.

It answers one question:

Is this change safe to submit?

preflight is intentionally offline, deterministic, and boring. It is designed to catch obvious mistakes early and reduce avoidable review churn.

---

## Purpose

Modern development moves quickly, and small mistakes are easy to miss until they reach review or CI. preflight provides a consistent, local gate that validates changes *before* they leave a developer’s machine.

It does not replace CI. It prevents unnecessary CI failures.

---

## What it checks

preflight operates only on **staged changes** and never mutates the repository.

By default, it performs the following checks:

- **Secrets**  
  Scans the staged diff for common secret patterns (API keys, private keys, tokens).

- **Large files**  
  Blocks staged files that exceed a size threshold (default: 5 MB).

- **Repository hygiene**  
  Verifies required files exist at the repo root (`README.md`, `LICENSE`).

- **Tests**  
  Detects and runs the project’s test suite if present:
  - `pytest` for Python
  - `npm test` for Node
  - `go test ./...` for Go  
  If no tests are detected, a warning is printed but the check does not fail.

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | All checks passed |
| 1 | One or more checks failed |
| 2 | Usage error or environment problem (e.g., not a git repo) |
---

## What it does *not* do

preflight deliberately does not:

- Read unstaged changes
- Modify files
- Access the network
- Use AI or heuristics
- Attempt to auto-fix failures
- Act as a policy engine

All checks are explicit and deterministic.

---

### Requirements
- Python 3.10 or newer
- pip installed for that Python
- git available on PATH

### Recommended

Install in editable mode from the project root:

```bash
python3 -m pip install -e .

## Installation

Install in editable mode from the project root:

```bash
python3 -m pip install -e .

```
# Using a virtual environment (VENV)
``` bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
```
# User-level install (no admin rights)
``` bash
python3 -m pip install --user -e .
```
## Usage

``` bash
preflight check            # human-readable output
preflight check --json     # machine-readable JSON
preflight check
echo $?                    # with exit code
```


## License

MIT
