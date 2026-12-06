#!/usr/bin/env python3
"""Create and compare source and toolchain fingerprints without cache writes."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
from typing import Mapping

SCHEMA_VERSION = "0.5"
POLICY_VERSION = "0.5"
ENVIRONMENT_KEYS = ("CC", "CXX", "CFLAGS", "CXXFLAGS", "RUSTFLAGS", "RUSTC_WRAPPER", "GOTOOLCHAIN", "PYTHONHASHSEED")
EXCLUDED_PARTS = {".git", ".venv", "node_modules", "target", "build", "dist", "__pycache__", ".codegraph"}
SECRET_NAMES = {".envrc", ".netrc", ".npmrc", ".pypirc", "credentials", "credentials.json",
                "id_dsa", "id_ecdsa", "id_ed25519", "id_rsa"}
SECRET_SUFFIXES = (".key", ".pem", ".p12", ".pfx")


def _is_secret_file(relative: Path) -> bool:
    name = relative.name.lower()
    return name == ".env" or name.startswith(".env.") or name in SECRET_NAMES or name.endswith(SECRET_SUFFIXES)


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def _file_records(root: Path) -> list[dict]:
    records = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if (EXCLUDED_PARTS.intersection(relative.parts) or _is_secret_file(relative)
                or not path.is_file() or path.is_symlink()):
            continue
        content = path.read_bytes()
        records.append({
            "path": relative.as_posix(),
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
            "executable": bool(path.stat().st_mode & 0o111),
        })
    return records


def capture(project: Path, environment: Mapping[str, str] | None = None) -> dict:
    root = project.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("project must identify a directory")
    source = os.environ if environment is None else environment
    result = {
        "schema_version": SCHEMA_VERSION,
        "policy_version": POLICY_VERSION,
        "project": str(root),
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "files": _file_records(root),
        "environment": {key: source[key] for key in ENVIRONMENT_KEYS if source.get(key)},
        "toolchain": {"python": platform.python_version(), "implementation": sys.implementation.name},
        "platform": {"system": platform.system(), "machine": platform.machine()},
    }
    digest_input = {key: value for key, value in result.items() if key != "timestamp"}
    result["digest"] = hashlib.sha256(_canonical(digest_input)).hexdigest()
    return result


def compare(before: Mapping[str, object], after: Mapping[str, object]) -> dict:
    reasons = []
    before_files = {item["path"]: (item["sha256"], item.get("executable", False)) for item in before.get("files", [])}
    after_files = {item["path"]: (item["sha256"], item.get("executable", False)) for item in after.get("files", [])}
    changed_files = sorted(path for path in set(before_files) | set(after_files) if before_files.get(path) != after_files.get(path))
    before_env = before.get("environment", {})
    after_env = after.get("environment", {})
    changed_environment = sorted(key for key in set(before_env) | set(after_env) if before_env.get(key) != after_env.get(key))
    if before.get("policy_version") != after.get("policy_version"):
        reasons.append("POLICY_CHANGED")
    if before.get("toolchain") != after.get("toolchain") or before.get("platform") != after.get("platform"):
        reasons.append("TOOLCHAIN_CHANGED")
    if changed_files or changed_environment or before.get("project") != after.get("project"):
        reasons.append("INPUT_CHANGED")
    return {
        "outcome": "changed" if reasons else "unchanged",
        "reason_codes": reasons,
        "changed_files": changed_files,
        "changed_environment": changed_environment,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    capture_parser = sub.add_parser("fingerprint")
    capture_parser.add_argument("--project", type=Path, default=Path.cwd())
    compare_parser = sub.add_parser("compare")
    compare_parser.add_argument("--before", type=Path, required=True)
    compare_parser.add_argument("--after", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "fingerprint":
            result = capture(args.project)
        else:
            result = compare(json.loads(args.before.read_text(encoding="utf-8")),
                             json.loads(args.after.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "command": args.command,
                          "outcome": "error", "error_code": "invalid_input", "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
