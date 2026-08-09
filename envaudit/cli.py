"""Command line entry point for the env file auditor."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .audit import SchemaError, audit, load_schema, parse_env
from .store import AuditStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envaudit",
        description="Diff .env files against a required-key schema.",
    )
    parser.add_argument("env", type=Path, help="env file to inspect")
    parser.add_argument(
        "schema",
        type=Path,
        help="schema file (JSON list or object with required)",
    )
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--db", type=Path, default=None, help="record the run in a sqlite database")
    parser.add_argument(
        "--history",
        type=int,
        default=0,
        metavar="N",
        help="show the last N stored runs",
    )
    return parser


def render_text(report) -> str:
    lines = []
    for finding in report.findings:
        if finding.status == "ok":
            continue
        detail = f" ({finding.detail})" if finding.detail else ""
        lines.append(f"{finding.status:>7}  {finding.key}{detail}")
    if not lines:
        lines.append("all required keys present and non-empty")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        schema_keys = load_schema(args.schema)
    except (OSError, json.JSONDecodeError, SchemaError) as exc:
        print(f"schema error: {exc}", file=sys.stderr)
        return 2
    try:
        env_values = parse_env(args.env.read_text(encoding="utf-8"))
    except OSError as exc:
        print(f"env error: {exc}", file=sys.stderr)
        return 2

    report = audit(env_values, schema_keys, str(args.env), str(args.schema))

    if args.db is not None:
        with AuditStore(args.db) as store:
            store.record(report)
            if args.history:
                for row in store.history(args.history):
                    print(
                        f"#{row['id']} ok={bool(row['ok'])} "
                        f"missing={row['missing_count']} empty={row['empty_count']}"
                    )

    if args.json:
        print(json.dumps(report.as_dict(), indent=2))
    else:
        print(render_text(report))
    return 0 if report.ok else 1
