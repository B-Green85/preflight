# preflight

Local pre-commit/PR sanity checks. Deterministic, offline.

## Installation (explicit)

Preflight is a **developer CLI** intended to be installed using Python.  
The recommended and most reliable method is to invoke `pip` through Python directly.

### Requirements
- Python 3.10 or newer
- pip installed for that Python
- git available on PATH

### Recommended (works on all platforms)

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

### Checks

| Check | What it does | Fail condition |
|-------|-------------|----------------|
| **Secrets** | Scans staged diff for common secret patterns (AWS keys, API tokens, private key headers, GitHub tokens) | Any match found |
| **Large files** | Checks staged file sizes against a threshold | Any file > 5 MB (override with `--max-file-size BYTES`) |
| **Repo hygiene** | Verifies README.md and LICENSE exist at repo root | Missing file(s) |
| **Tests** | Detects and runs pytest, npm test, or go test | Test suite fails (warns if no framework detected) |

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | All checks passed |
| 1 | One or more checks failed |
| 2 | Usage error or environment problem (e.g., not a git repo) |

## License

MIT
