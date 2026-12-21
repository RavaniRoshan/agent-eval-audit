#!/usr/bin/env python3
"""List failed cases outside a smoke set. Python 3.10+, no dependencies."""
import argparse
import json
from pathlib import Path


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def audit(smoke, full):
    if not isinstance(full, dict) or set(full) != {"revision", "expected", "results"}:
        raise ValueError("full JSON needs revision, expected and results")
    revision, rows = full["revision"], full["results"]
    if not isinstance(revision, str) or not revision.strip():
        raise ValueError("missing revision")
    if not isinstance(rows, dict) or not rows or type(full["expected"]) is not int:
        raise ValueError("provide a nonempty results object and an integer expected count")
    if full["expected"] != len(rows):
        raise ValueError("full results count differs from the independent manifest count")
    if not smoke or len(smoke) != len(set(smoke)):
        raise ValueError("empty smoke list or duplicate ID")
    if any(not k or k != k.strip() or not k.isprintable() for k in [*smoke, *rows]):
        raise ValueError("blank, padded or nonprinting case ID")
    if set(smoke) - rows.keys():
        raise ValueError("smoke ID absent from full results; check revision and IDs")
    if any(v not in ("pass", "fail") for v in rows.values()):
        raise ValueError("resolve errors, retries and missing verdicts before auditing")
    failed = {k for k, v in rows.items() if v == "fail"}
    return dict(revision=revision, cases=len(rows), selected=len(smoke),
                failures=len(failed), failures_inside=sorted(failed.intersection(smoke)),
                failures_outside=sorted(failed.difference(smoke)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("smoke", type=Path)
    cli.add_argument("full", type=Path)
    args = cli.parse_args()
    try:
        ids = args.smoke.read_text(encoding="utf-8").splitlines()
        run = json.loads(args.full.read_text(encoding="utf-8"), object_pairs_hook=unique)
        print(json.dumps(audit(ids, run), indent=2))
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
