#!/usr/bin/env python3
"""Generate verified Embercache reference docs into a fresh output directory."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys


def inventory(root: Path) -> dict:
    root = root.expanduser().resolve(strict=True)
    version_path = root / "VERSION"
    version = version_path.read_text(encoding="utf-8").strip() if version_path.is_file() else "unknown"
    scripts = sorted(path.relative_to(root).as_posix() for path in (root / "scripts").glob("*.py"))
    tests = sorted(path.relative_to(root).as_posix() for path in (root / "tests").glob("test_*.py"))
    dashboard = sorted(path.relative_to(root).as_posix() for path in (root / "dashboard").rglob("*") if path.is_file())
    return {"version": version, "scripts": scripts, "tests": tests, "dashboard": dashboard}


def _list(items: list[str]) -> str:
    return "\n".join(f"- `{item}`" for item in items) or "- None found"


def render(data: dict) -> dict[str, str]:
    reference = f"""# Embercache reference

Generated from the current source tree by `documenter`. This file describes inventory, not release approval.

## Version

`{data['version']}`

## Scripts

{_list(data['scripts'])}

## Tests

{_list(data['tests'])}

## Dashboard files

{_list(data['dashboard'])}

## Verification

Run `python3 -m unittest discover -s tests -q` to run the repository test suite. Run `python3 tools/build_installer.py` to rebuild the standalone installer.

The generated reference does not claim hosted CI, cross-platform compatibility, cache savings, or final release readiness.
"""
    readme = f"""# Embercache

This documentation was generated from the current repository at version `{data['version']}`.

Read `REFERENCE.md` for the current source and test inventory. The generated files do not replace roadmap, governance, or user-authored documentation unless you pass the explicit `--replace` option to `documenter`.
"""
    return {"README.md": readme, "REFERENCE.md": reference}


def generate(root: Path, output: Path, replace: bool = False) -> dict:
    data = inventory(root)
    output = output.expanduser().absolute()
    if output.exists():
        if not replace:
            raise FileExistsError(f"documentation output already exists: {output}")
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=False)
    for name, content in render(data).items():
        (output / name).write_text(content, encoding="utf-8")
    return {"output": str(output), **data}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replace", action="store_true", help="replace an existing output directory")
    args = parser.parse_args(argv)
    try:
        print(generate(args.root, args.output, args.replace))
    except (OSError, ValueError) as exc:
        print(f"documenter: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
