#!/usr/bin/env python3
"""CLI wrapper for the status-rollup skill: roll up a directory of per-engagement status files.

    run.py <dir> --json                 # raw computed rollup as JSON (default)
    run.py <dir> --internal             # model-free internal exec summary (Markdown)
    run.py <dir> --customer "<name>"    # model-free customer-safe update for one engagement
    run.py <dir> --asof 2026-12-14      # override "today" (else an asof: field, else the default)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from statusrollup import customer_update, find_engagement, internal_summary, rollup  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", help="directory of per-engagement YAML status files")
    ap.add_argument("--asof", help="fixed 'today' as YYYY-MM-DD (overrides any asof: field)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--json", action="store_true", help="raw computed rollup as JSON (default)")
    g.add_argument("--internal", action="store_true", help="model-free internal exec summary")
    g.add_argument("--customer", metavar="NAME", help="model-free customer update for one engagement")
    a = ap.parse_args()

    data = rollup(a.dir, asof=a.asof)
    if a.internal:
        print(internal_summary(data))
    elif a.customer:
        e = find_engagement(data, a.customer)
        if e is None:
            names = ", ".join(f'"{x["name"]}"' for x in data["engagements"])
            sys.exit(f"unknown engagement: {a.customer!r}. Known: {names}")
        print(customer_update(e))
    else:
        print(json.dumps(data, indent=2, default=str))


if __name__ == "__main__":
    main()
