#!/usr/bin/env python3
"""Embercache: bounded project detection and cache diagnostics (stdlib only)."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

MANIFESTS = {
    "rust": ("Cargo.toml", "Cargo.lock", "rust-toolchain", "rust-toolchain.toml", ".cargo/config.toml"),
    "cpp": ("CMakeLists.txt", "CMakePresets.json", "CMakeUserPresets.json", "meson.build", "Makefile"),
    "javascript": ("package.json", "package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "pnpm-workspace.yaml", "bun.lock", "bun.lockb", "yarn.lock", ".nvmrc", ".node-version"),
    "python": ("pyproject.toml", "uv.lock", "requirements.txt", "requirements.lock", "poetry.lock", "Pipfile.lock", ".python-version"),
    "go": ("go.mod", "go.sum", "go.work"),
    "containers": ("Dockerfile", "compose.yaml", "compose.yml", "docker-compose.yml"),
    "tasks": ("turbo.json", "nx.json", "tsconfig.json", "eslint.config.js", "eslint.config.mjs", "eslint.config.ts", "ruff.toml", ".ruff.toml", "vite.config.ts", "vite.config.js", "next.config.js", "next.config.mjs", "next.config.ts"),
}
LOCK_MANAGERS = {
    "package-lock.json": "npm", "npm-shrinkwrap.json": "npm",
    "pnpm-lock.yaml": "pnpm", "bun.lock": "bun", "bun.lockb": "bun", "yarn.lock": "yarn",

}
SCHEMA_VERSION = "0.2"


def _envelope(command: str, result: dict) -> dict:
    return {
        **result,
        "schema_version": SCHEMA_VERSION,
        "command": command,
        "outcome": "ok",
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "evidence": [],
        "tool_versions": None,
    }


def _detect(project: Path) -> dict:
    project = project.expanduser().resolve(strict=True)
    if not project.is_dir():
        raise ValueError("--project must identify a directory")
    found = {kind: [name for name in names if (project / name).is_file()]
             for kind, names in MANIFESTS.items()}
    found = {kind: names for kind, names in found.items() if names}
    manager_hint = None
    warnings = []
    package = project / "package.json"
    if package.is_file():
        if package.stat().st_size > 1_048_576:
            warnings.append("package.json exceeds the detection size limit; read it separately")
        else:
            try:
                data = json.loads(package.read_text(encoding="utf-8"))
                value = data.get("packageManager") if isinstance(data, dict) else None
                if isinstance(value, str) and re.fullmatch(r"(?:npm|pnpm|bun|yarn)@[A-Za-z0-9.+_-]+", value):
                    manager_hint = value
            except (ValueError, OSError):
                warnings.append("package.json could not be parsed; resolve before selecting a manager")
    lock_managers = sorted({manager for lock, manager in LOCK_MANAGERS.items() if (project / lock).is_file()})
    if len(lock_managers) > 1:
        warnings.append("Multiple JavaScript lockfile managers: inspect repository instructions; do not pick one automatically")
    return {
        "project": str(project), "scope": "specified directory only; no recursive scan",
        "manifests": found, "package_manager_hint": manager_hint,
        "lockfile_managers": lock_managers,
        "local_state_present": [name for name in ("node_modules", ".venv", "target", "build", ".next/cache", "node_modules/.vite", ".ruff_cache", ".turbo", ".nx/cache") if (project / name).exists()],
        "compiler_wrapper_variables_set": [key for key in ("RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER", "CC", "CXX") if os.environ.get(key)],
        "warnings": warnings,
    }


def detect(project: Path) -> dict:
    return _envelope("detect", _detect(project))


def probe(command: list[str], project: Path) -> dict:
    executable = shutil.which(command[0])
    if executable is None:
        return {"command": command, "status": "missing"}
    # Preserve multicall symlinks (cargo/rustc), but fix relative PATH entries
    # before subprocess changes its working directory to the project.
    executable = os.path.abspath(executable)
    env = dict(os.environ)
    # Prevent package-manager shims and Go toolchain selection from downloading.
    env.update(COREPACK_ENABLE_NETWORK="0", COREPACK_ENABLE_DOWNLOAD_PROMPT="0",
               GOTOOLCHAIN="local", RUSTUP_AUTO_INSTALL="0",
               pnpm_config_pm_on_fail="error", pnpm_config_runtime_on_fail="error",
               npm_config_manage_package_manager_versions="false")
    try:
        result = subprocess.run([executable, *command[1:]], cwd=project, env=env,
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=12, check=False)
    except subprocess.TimeoutExpired:
        return {"command": command, "status": "timeout", "timeout_seconds": 12}
    except OSError as exc:
        return {"command": command, "status": "error", "error": str(exc)}
    output = (result.stdout + ("\n" if result.stdout and result.stderr else "") + result.stderr).strip()
    return {"command": command, "executable": executable,
            "status": "ok" if result.returncode == 0 else "failed",
            "exit_code": result.returncode, "output": output[:1800],
            "truncated": len(output) > 1800}


def doctor(project: Path, all_tools: bool = False) -> dict:
    result = _detect(project)
    kinds = set(MANIFESTS) if all_tools else set(result["manifests"])
    commands: list[list[str]] = []
    if "rust" in kinds:
        commands += [["rustc", "--version"], ["cargo", "--version"], ["sccache", "--version"]]
    if "cpp" in kinds:
        commands += [["ccache", "--version"], ["cmake", "--version"], ["ninja", "--version"]]
    if "javascript" in kinds:
        commands += [["node", "--version"]]
        managers = {"npm", "pnpm", "bun", "yarn"} if all_tools else set(result["lockfile_managers"])
        hint = result["package_manager_hint"]
        if hint:
            managers.add(hint.split("@", 1)[0])
        if not managers:
            managers.add("npm")
        for manager in sorted(managers):
            commands.append([manager, "--version"])
            if manager == "npm":
                commands.append(["npm", "config", "get", "cache"])
            elif manager == "pnpm":
                commands.append(["pnpm", "store", "path"])
    if "python" in kinds:
        commands += [["uv", "--version"], ["uv", "cache", "dir"], ["ruff", "--version"]]
        commands.append([sys.executable, "-I", "-m", "pip", "cache", "dir"])
    if "go" in kinds:
        commands += [["go", "version"], ["go", "env", "GOCACHE", "GOMODCACHE"]]
    if "containers" in kinds:
        commands += [["docker", "--version"], ["docker", "buildx", "version"]]
    result["probes"] = [probe(command, Path(result["project"])) for command in commands]
    result["notes"] = [
        "Detection does not establish dependency validity or test success.",
        "Probe failures are reported; this command does not install tools or purge caches.",
        "Missing means not found on PATH; check an existing private utility prefix before installing a duplicate.",
        "Corepack, pnpm, Go and rustup automatic toolchain downloads are disabled for these probes.",
        "Use the project interpreter for Python work; the pip probe is for this helper's interpreter.",
        "Run compiler-cache statistics manually after an actual build; sccache statistics can start its server.",
    ]
    return _envelope("doctor", result)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("detect", "doctor"):
        item = sub.add_parser(name)
        item.add_argument("--project", type=Path, default=Path.cwd())
        if name == "doctor":
            item.add_argument("--all-tools", action="store_true", help="probe all supported tool families")
    args = parser.parse_args(argv)
    try:
        result = detect(args.project) if args.command == "detect" else doctor(args.project, args.all_tools)
    except (OSError, ValueError) as exc:
        error_code = "invalid_project" if isinstance(exc, (FileNotFoundError, NotADirectoryError, ValueError)) else "filesystem_error"
        print(json.dumps({
            "schema_version": SCHEMA_VERSION,
            "command": args.command,
            "outcome": "error",
            "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
            "error_code": error_code,
            "error": str(exc),
        }), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
