#!/usr/bin/env python3
"""Keep local benchmark history and render a dependency-free HTML report."""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import statistics
import sys

SCHEMA_VERSION = "0.3"


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError
                records.append(value)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError(f"invalid history: {path}") from exc
    return records


def append(path: Path, record: dict) -> None:
    if not isinstance(record, dict):
        raise ValueError("record must be an object")
    load(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, sort_keys=True) + "\n")


def summary(records: list[dict]) -> dict:
    values = [record["median_seconds"] for record in records if isinstance(record.get("median_seconds"), (int, float))]
    if not values:
        return {"schema_version": SCHEMA_VERSION, "status": "NO_DATA", "count": 0}
    return {"schema_version": SCHEMA_VERSION, "status": "OK", "count": len(values),
            "median_seconds": statistics.median(values), "spread_seconds": max(values) - min(values)}


def render_html(records: list[dict]) -> str:
    payload = html.escape(json.dumps({"summary": summary(records), "records": records}, indent=2))
    return f"""<!doctype html>
<html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Embercache report</title>
<style>body{{font:16px system-ui;max-width:900px;margin:2rem auto;padding:0 1rem}}pre{{white-space:pre-wrap;background:#f4f4f4;padding:1rem;border-radius:.5rem}}</style>
<h1>Embercache measurement report</h1><p>Local records only. Missing data is not a performance claim.</p><pre>{payload}</pre>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        args.output.write_text(render_html(load(args.history)), encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"report: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
