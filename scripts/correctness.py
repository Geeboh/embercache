#!/usr/bin/env python3
"""Compare clean and cached output trees by content, without accepting cache hits."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

SCHEMA_VERSION = "0.4-correctness"
EXCLUDED = {".git", ".codegraph", "__pycache__"}


def snapshot(root: Path) -> dict[str, str]:
    root = root.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("output root must be a directory")
    result = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.is_file() and not path.is_symlink() and not EXCLUDED.intersection(relative.parts):
            result[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def compare(clean: Path, cached: Path) -> dict:
    clean_files = snapshot(clean)
    cached_files = snapshot(cached)
    mismatches = []
    for path in sorted(set(clean_files) | set(cached_files)):
        if path not in cached_files:
            mismatches.append({"path": path, "reason": "MISSING_OUTPUT"})
        elif path not in clean_files:
            mismatches.append({"path": path, "reason": "EXTRA_OUTPUT"})
        elif clean_files[path] != cached_files[path]:
            mismatches.append({"path": path, "reason": "CONTENT_CHANGED"})
    return {"schema_version": SCHEMA_VERSION, "equivalent": not mismatches, "mismatches": mismatches,
            "clean_files": len(clean_files), "cached_files": len(cached_files)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clean", type=Path, required=True)
    parser.add_argument("--cached", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = compare(args.clean, args.cached)
    except (OSError, ValueError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["equivalent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
