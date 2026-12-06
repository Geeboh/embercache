#!/usr/bin/env python3
"""Store and verify local content-addressed objects without a network service."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import fcntl
import tempfile
SCHEMA_VERSION = "0.5"
DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def _root(path: Path) -> Path:
    path = path.expanduser().absolute()
    if path.exists() and path.is_symlink():
        raise ValueError(f"Refusing symlinked store root: {path}")
    return path


@contextmanager
def locked(root: Path):
    root = _root(root)
    root.mkdir(parents=True, exist_ok=True)
    path = root / ".lock"
    with path.open("a+") as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            yield path
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def usage(root: Path) -> int:
    root = _root(root)
    objects = root / "objects"
    return sum(path.stat().st_size for path in objects.glob("*/*") if path.is_file() and not path.is_symlink())


def _valid_digest(value: str) -> str:
    if not isinstance(value, str) or not DIGEST.fullmatch(value):
        raise ValueError("invalid digest")
    return value


def _object_path(root: Path, digest: str) -> Path:
    digest = _valid_digest(digest)
    return root / "objects" / digest[:2] / digest


def _write_atomic(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def put(root: Path, content: bytes, quota_bytes: int | None = None) -> str:
    root = _root(root)
    with locked(root):
        digest = hashlib.sha256(content).hexdigest()
        destination = _object_path(root, digest)
        if destination.exists():
            if get(root, digest) != content:
                raise ValueError("existing object is corrupt")
            return digest
        if quota_bytes is not None and (usage(root) + len(content)) > quota_bytes:
            raise ValueError("quota exceeded")
        _write_atomic(destination, content)
        if get(root, digest) != content:
            destination.unlink(missing_ok=True)
            raise ValueError("stored object failed integrity check")
        return digest


def get(root: Path, digest: str) -> bytes:
    path = _object_path(_root(root), digest)
    if not path.is_file() or path.is_symlink():
        raise FileNotFoundError(f"object not found: {digest}")
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(f"corrupt object: {digest}")
    return content


def _manifest_path(root: Path, name: str) -> Path:
    path = PurePosixPath(name)
    if path.is_absolute() or len(path.parts) != 1 or path.parts[0] in ("", ".", "..") or not name.endswith(".json"):
        raise ValueError("invalid manifest name")
    return _root(root) / "manifests" / path.parts[0]


def write_manifest(root: Path, name: str, objects: list[str]) -> Path:
    root = _root(root)
    with locked(root):
        path = _manifest_path(root, name)
        normalized = sorted({_valid_digest(value) for value in objects})
        content = json.dumps({"schema_version": SCHEMA_VERSION, "objects": normalized}, indent=2).encode("utf-8") + b"\n"
        _write_atomic(path, content)
        return path


def _referenced(root: Path) -> set[str]:
    manifests = _root(root) / "manifests"
    referenced = set()
    if not manifests.exists():
        return referenced
    for path in manifests.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        referenced.update(_valid_digest(value) for value in data.get("objects", []))
    return referenced


def gc(root: Path) -> list[str]:
    root = _root(root)
    with locked(root):
        referenced = _referenced(root)
        objects = root / "objects"
        removed = []
        if not objects.exists():
            return removed
        for path in sorted(objects.glob("*/[0-9a-f]*")):
            if path.is_file() and DIGEST.fullmatch(path.name) and path.name not in referenced:
                path.unlink()
                removed.append(path.name)
        return removed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    put_parser = sub.add_parser("put")
    put_parser.add_argument("--root", type=Path, required=True)
    put_parser.add_argument("--file", type=Path, required=True)
    get_parser = sub.add_parser("get")
    get_parser.add_argument("--root", type=Path, required=True)
    get_parser.add_argument("--digest", required=True)
    gc_parser = sub.add_parser("gc")
    gc_parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "put":
            result = {"digest": put(args.root, args.file.read_bytes())}
        elif args.command == "get":
            result = {"digest": args.digest, "bytes": len(get(args.root, args.digest))}
        else:
            result = {"removed": gc(args.root)}
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "command": args.command,
                          "outcome": "error", "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
