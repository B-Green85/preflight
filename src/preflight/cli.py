"""CLI entry point for preflight."""

from __future__ import annotations

import argparse
import sys

from preflight.git import GitError
from preflight.output import format_human, format_json
from preflight.runner import run_all_checks


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="preflight",
        description="Local pre-commit/PR sanity checks.",
    )
    sub = parser.add_subparsers(dest="command")

    check_parser = sub.add_parser("check", help="Run all preflight checks")
    check_parser.add_argument(
        "--json",
        dest="json_output",
        action="store_true",
        default=False,
        help="Output results as JSON",
    )
    check_parser.add_argument(
        "--max-file-size",
        type=int,
        default=None,
        metavar="BYTES",
        help="Override the large-file threshold in bytes (default: 5242880)",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 2

    if args.command == "check":
        return _cmd_check(args)

    return 2


def _cmd_check(args: argparse.Namespace) -> int:
    try:
        results = run_all_checks(max_file_size=args.max_file_size)
    except GitError as exc:
        if args.json_output:
            import json

            print(json.dumps({"error": str(exc)}))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json_output:
        print(format_json(results))
    else:
        print(format_human(results))

    return 0 if results.passed else 1


def cli_main() -> None:
    """Entry point for console_scripts."""
    sys.exit(main())
