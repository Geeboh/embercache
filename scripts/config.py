#!/usr/bin/env python3
"""Resolve versioned Embercache configuration with explainable precedence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

SCHEMA_VERSION = 2
LAYERS = ("defaults", "user", "project", "cli")


def migrate(value: dict) -> dict:
    if not isinstance(value, dict):
        raise ValueError("config must be an object")
    version = value.get("schema_version", 1)
    if not isinstance(version, int) or version > SCHEMA_VERSION or version < 1:
        raise ValueError("unsupported config schema")
    result = dict(value)
    if version == 1:
        if "cache_dir" in result and "store_root" not in result:
            result["store_root"] = result["cache_dir"]
        result["schema_version"] = SCHEMA_VERSION
    return result


def resolve(defaults: dict, user: dict, project: dict, cli: dict) -> dict:
    config = {}
    sources = {}
    for name, layer in zip(LAYERS, (defaults, user, project, cli)):
        migrated = migrate(layer)
        for key, value in migrated.items():
            if key == "schema_version":
                continue
            config[key] = value
            sources[key] = name
    config["schema_version"] = SCHEMA_VERSION
    return {"schema_version": SCHEMA_VERSION, "config": config, "sources": sources}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = migrate(json.loads(args.config.read_text(encoding="utf-8")))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
