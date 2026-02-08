# Freeze: preflight v0.1.0

Scope
- Operates on staged git changes only
- Checks:
  - common secret patterns in staged diff
  - large staged files (default 5 MB)
  - README.md and LICENSE presence
  - detects and runs tests if present
- Deterministic output
- No network access
- No AI usage

Exit codes
- 0: all checks passed
- 1: one or more checks failed
- 2: environment error (not a git repo, git unavailable)
