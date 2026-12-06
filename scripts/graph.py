#!/usr/bin/env python3
"""Build a deterministic, path-confined Python dependency closure."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path, PurePosixPath
import sys

SCHEMA_VERSION = "0.4-graph"


def _safe(root: Path, name: str) -> Path:
    rel = PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("path escapes project root")
    path = (root / Path(*rel.parts)).resolve()
    if root.resolve() not in path.parents and path != root.resolve():
        raise ValueError("path escapes project root")
    return path


def _module_path(root: Path, module: str) -> str | None:
    parts = module.split(".")
    candidates = [root.joinpath(*parts).with_suffix(".py"), root.joinpath(*parts, "__init__.py")]
    for candidate in candidates:
        if candidate.is_file() and not candidate.is_symlink():
            return candidate.relative_to(root).as_posix()
    return None


def _imports(root: Path, relative: str) -> list[str]:
    path = _safe(root, relative)
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=relative)
    except (OSError, SyntaxError) as exc:
        raise ValueError(f"cannot parse dependency source: {relative}") from exc
    package = list(PurePosixPath(relative).parts[:-1])
    if package and package[-1].endswith(".py"):
        package.pop()
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                resolved = _module_path(root, alias.name)
                if resolved:
                    found.add(resolved)
        elif isinstance(node, ast.ImportFrom):
            base = package[: max(0, len(package) - node.level + 1)] if node.level else []
            module = ".".join(base + ([node.module] if node.module else []))
            if module:
                resolved = _module_path(root, module)
                if resolved:
                    found.add(resolved)
            for alias in node.names:
                if alias.name == "*":
                    continue
                candidate = f"{module}.{alias.name}" if module else alias.name
                resolved = _module_path(root, candidate)
                if resolved:
                    found.add(resolved)
    return sorted(found)


def closure(root: Path, seeds: list[str]) -> list[str]:
    root = root.expanduser().resolve(strict=True)
    queue = list(seeds)
    seen = set()
    while queue:
        current = queue.pop(0)
        path = _safe(root, current)
        if not path.is_file():
            raise ValueError(f"unknown dependency seed: {current}")
        if current in seen:
            continue
        seen.add(current)
        queue.extend(dep for dep in _imports(root, current) if dep not in seen)
    locks = sorted(path.relative_to(root).as_posix() for path in root.glob("*.lock") if path.is_file())
    return sorted(seen) + locks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("seeds", nargs="+" )
    args = parser.parse_args(argv)
    try:
        result = {"schema_version": SCHEMA_VERSION, "files": closure(args.project, args.seeds)}
    except (OSError, ValueError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
