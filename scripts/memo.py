#!/usr/bin/env python3
"""Memoize explicitly read-only tool results with complete input provenance."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

SCHEMA_VERSION = "0.7"
ENVIRONMENT_KEYS = ("CC", "CXX", "CFLAGS", "CXXFLAGS", "RUSTFLAGS", "PYTHONHASHSEED")


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def _environment(values: dict[str, str]) -> dict[str, str]:
    return {key: values[key] for key in ENVIRONMENT_KEYS if key in values}

def key(command: list[str], cwd: Path, environment: dict[str, str], tool_version: str) -> str:
    payload = {
        "schema_version": SCHEMA_VERSION,
        "command": command,
        "cwd": str(cwd.expanduser().resolve()),
        "environment": _environment(environment),
        "tool_version": tool_version,
    }
    return hashlib.sha256(_canonical(payload)).hexdigest()


def _record_path(root: Path, digest: str) -> Path:
    return root.expanduser().absolute() / "records" / f"{digest}.json"


def _valid_record(path: Path, expected: str) -> dict | None:
    if not path.is_file() or path.is_symlink():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("key") != expected:
            return None
        if hashlib.sha256(record["stdout"].encode()).hexdigest() != record["stdout_sha256"]:
            return None
        if hashlib.sha256(record["stderr"].encode()).hexdigest() != record["stderr_sha256"]:
            return None
        return record
    except (OSError, ValueError, KeyError, TypeError):
        return None


def execute(root: Path, command: list[str], cwd: Path, environment: dict[str, str], tool_version: str, read_only: bool = False) -> dict:
    if not read_only:
        raise PermissionError("memo requires an explicit read-only authorization")
    if not command or any(not isinstance(item, str) or not item for item in command):
        raise ValueError("command must contain non-empty arguments")
    resolved_cwd = cwd.expanduser().resolve(strict=True)
    if not resolved_cwd.is_dir():
        raise ValueError("cwd must identify a directory")
    child_environment = dict(os.environ)
    child_environment.update(_environment(environment))
    digest = key(command, resolved_cwd, child_environment, tool_version)
    path = _record_path(root, digest)
    cached = _valid_record(path, digest)
    if cached is not None:
        cached["hit"] = True
        return cached
    result = subprocess.run(command, cwd=resolved_cwd, env=child_environment, text=True,
                            capture_output=True, check=False)
    output = {
        "schema_version": SCHEMA_VERSION,
        "key": digest,
        "hit": False,
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "stdout_sha256": hashlib.sha256(result.stdout.encode()).hexdigest(),
        "stderr_sha256": hashlib.sha256(result.stderr.encode()).hexdigest(),
        "provenance": {
            "command": command,
            "cwd": str(resolved_cwd),
            "environment": _environment(child_environment),
            "tool_version": tool_version,
            "captured_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        },
    }
    if result.returncode == 0:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.tmp")
        temporary.write_text(json.dumps(output, sort_keys=True) + "\n", encoding="utf-8")
        temporary.replace(path)
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--tool-version", required=True)
    parser.add_argument("--read-only", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    try:
        result = execute(args.root, command, args.cwd, _environment(dict(os.environ)), args.tool_version, args.read_only)
    except (OSError, ValueError, PermissionError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "outcome": "error", "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return result["returncode"]


if __name__ == "__main__":
    raise SystemExit(main())
