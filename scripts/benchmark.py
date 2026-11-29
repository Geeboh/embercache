#!/usr/bin/env python3
"""Measure repeated local commands without a shell or cache-savings claims."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

SCHEMA_VERSION = "0.3"
MAX_REPEAT = 100
MAX_TIMEOUT = 3600.0


def _timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _digest(stream) -> str:
    hasher = hashlib.sha256()
    stream.seek(0)
    for chunk in iter(lambda: stream.read(65536), b""):
        hasher.update(chunk)
    return hasher.hexdigest()


def _validate(command: list[str], project: Path, repeat: int, timeout: float) -> Path:
    if not command or any(not isinstance(item, str) or not item for item in command):
        raise ValueError("command must contain at least one non-empty argument")
    if not isinstance(repeat, int) or isinstance(repeat, bool) or not 1 <= repeat <= MAX_REPEAT:
        raise ValueError(f"repeat must be between 1 and {MAX_REPEAT}")
    if not 0 < timeout <= MAX_TIMEOUT:
        raise ValueError(f"timeout must be greater than 0 and at most {MAX_TIMEOUT:g} seconds")
    resolved = project.expanduser().resolve(strict=True)
    if not resolved.is_dir():
        raise ValueError("project must identify a directory")
    return resolved


def _sample(command: list[str], project: Path, timeout: float, index: int) -> dict:
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        started = time.perf_counter()
        try:
            completed = subprocess.run(command, cwd=project, stdout=stdout, stderr=stderr,
                                       timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            elapsed = time.perf_counter() - started
            return {"index": index, "status": "timeout", "elapsed_seconds": elapsed}
        elapsed = time.perf_counter() - started
        status = "ok" if completed.returncode == 0 else "failed"
        return {
            "index": index,
            "status": status,
            "returncode": completed.returncode,
            "elapsed_seconds": elapsed,
            "stdout_sha256": _digest(stdout),
            "stderr_sha256": _digest(stderr),
        }


def run(command: list[str], project: Path, repeat: int = 1, timeout: float = 120.0) -> dict:
    resolved = _validate(command, project, repeat, timeout)
    samples = [_sample(command, resolved, timeout, index) for index in range(repeat)]
    statuses = {sample["status"] for sample in samples}
    outcome = "ok" if statuses == {"ok"} else "timeout" if "timeout" in statuses else "failed"
    elapsed = [sample["elapsed_seconds"] for sample in samples]
    return {
        "schema_version": SCHEMA_VERSION,
        "command": command,
        "outcome": outcome,
        "timestamp": _timestamp(),
        "project": str(resolved),
        "repetitions": repeat,
        "median_seconds": statistics.median(elapsed),
        "spread_seconds": max(elapsed) - min(elapsed),
        "samples": samples,
        "notes": [
            "This command measures local execution only.",
            "It does not identify cache hits or claim savings.",
            "Commands run with an argv list and no shell.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    try:
        result = run(command, args.project, args.repeat, args.timeout)
    except (OSError, ValueError) as exc:
        print(json.dumps({
            "schema_version": SCHEMA_VERSION,
            "command": "benchmark",
            "outcome": "error",
            "error_code": "invalid_arguments" if isinstance(exc, ValueError) else "filesystem_error",
            "error": str(exc),
        }), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["outcome"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
