#!/usr/bin/env python3
"""Choose fixed or opt-in adaptive policy from complete measured costs."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

SCHEMA_VERSION = "0.8"
REQUIRED = ("baseline_seconds", "candidate_seconds", "lookup_seconds", "storage_seconds", "transfer_seconds", "maintenance_seconds")


def _complete(config: dict) -> bool:
    return all(key in config and isinstance(config[key], (int, float)) and not isinstance(config[key], bool)
               and math.isfinite(config[key]) and config[key] >= 0 for key in REQUIRED)


def choose(config: dict) -> dict:
    if not config.get("adaptive", False):
        return {"schema_version": SCHEMA_VERSION, "policy": "fixed", "adaptive": False, "reason": "ADAPTIVE_DISABLED"}
    if not _complete(config):
        return {"schema_version": SCHEMA_VERSION, "policy": "fixed", "adaptive": False, "reason": "INCOMPLETE_MEASUREMENT"}
    net_benefit = config["baseline_seconds"] - config["candidate_seconds"] - sum(config[key] for key in REQUIRED[2:])
    if net_benefit <= 0:
        return {"schema_version": SCHEMA_VERSION, "policy": "fixed", "adaptive": False,
                "reason": "NO_NET_BENEFIT", "net_benefit_seconds": net_benefit}
    return {"schema_version": SCHEMA_VERSION, "policy": "adaptive", "adaptive": True,
            "reason": "MEASURED_NET_BENEFIT", "net_benefit_seconds": net_benefit}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    args = parser.parse_args(argv)
    try:
        result = choose(json.loads(args.config.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "outcome": "error", "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
