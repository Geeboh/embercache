#!/usr/bin/env python3
"""Prepare a local, checksumed Embercache release bundle without publishing it."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

SCHEMA_VERSION = "release-0.2"


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(root: Path, output: Path) -> dict:
    root = root.expanduser().resolve(strict=True)
    output = output.expanduser().absolute()
    if output.exists():
        raise FileExistsError(f"release output already exists: {output}")
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    artifact = root / "dist/install_embercache.py"
    status = root / "docs/roadmap/RELEASE-STATUS.md"
    if not artifact.is_file() or not status.is_file():
        raise FileNotFoundError("build the artifact and provide release status before preparing a release")
    output.mkdir(parents=True)
    files = {"VERSION": root / "VERSION", "install_embercache.py": artifact, "RELEASE-STATUS.md": status}
    entries = []
    for name, source in files.items():
        destination = output / name
        shutil.copy2(source, destination)
        entries.append({"path": name, "bytes": destination.stat().st_size, "sha256": _hash(destination)})
    entries.sort(key=lambda item: item["path"])
    checksums = "".join(f"{entry['sha256']}  {entry['path']}\n" for entry in entries)
    (output / "SHA256SUMS").write_text(checksums, encoding="utf-8")
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "version": version,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "files": entries,
        "verification": {
            "tests": "python3 -m unittest discover -s tests -q",
            "artifact": "python3 tools/build_installer.py",
            "publication": "blocked until release gates and approval pass",
        },
    }
    (output / "RELEASE-MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"output": str(output), "version": version, "files": entries}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(prepare(args.root, args.output), indent=2))
    except (OSError, ValueError) as exc:
        print(f"release: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
