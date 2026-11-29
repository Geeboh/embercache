#!/usr/bin/env python3
"""Discover Embercache state in an explicit OMP agent directory without editing it."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

SCHEMA_VERSION = "0.6-omp"
NAME = "embercache"
BEGIN = "<!-- embercache:begin -->"


def _digest(path: Path) -> str | None:
    if not path.is_file() or path.is_symlink():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def discover(agent_dir: Path) -> dict:
    agent = agent_dir.expanduser().absolute()
    if agent.exists() and agent.is_symlink():
        raise ValueError("agent directory must not be a symlink")
    target = agent / "skills" / NAME
    rules = agent / "RULES.md"
    state_path = target / ".embercache-install.json"
    state = None
    state_status = "missing"
    if state_path.is_file() and not state_path.is_symlink():
        try:
            value = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(value, dict) and value.get("name") == NAME and isinstance(value.get("hashes"), dict):
                state = value
                state_status = "managed"
            else:
                state_status = "malformed"
        except (OSError, ValueError, json.JSONDecodeError):
            state_status = "malformed"
    rule_present = False
    if rules.is_file() and not rules.is_symlink():
        rule_present = BEGIN in rules.read_text(encoding="utf-8")
    return {
        "schema_version": SCHEMA_VERSION,
        "observed_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "agent_dir": str(agent),
        "skill_dir": str(target),
        "installed": target.is_dir(),
        "managed": state is not None,
        "state": state_status,
        "version": state.get("version") if state else None,
        "rule_present": rule_present,
        "skill_digest": _digest(state_path),
        "note": "Read-only discovery; no OMP configuration or unrelated files are scanned.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(discover(args.agent_dir), indent=2))
    except (OSError, ValueError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "error": str(exc)}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
