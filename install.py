#!/usr/bin/env python3
"""Install the standalone Embercache skill into one OMP user/profile directory."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tempfile

def version_from_checkout() -> str:
    path = Path(__file__).resolve().parent / "VERSION"
    return path.read_text(encoding="utf-8").strip()


VERSION = version_from_checkout()
NAME = "embercache"
STATE = ".embercache-install.json"
BEGIN = "<!-- embercache:begin -->"
END = "<!-- embercache:end -->"
RULE = """<!-- embercache:begin -->
For repository setup, dependency installation, builds, tests or cache diagnosis,
read the `embercache` skill and only its relevant references. This applies to
main agents and task subagents. Reuse findings until relevant inputs change.
Preserve the repository's manager, lockfile, toolchain, wrappers and valid
caches; keep mutable build/install directories separate per worktree. Install
missing tools only when needed for the authorized task. Do not routinely purge
caches or treat cache hits as acceptance evidence. Use open-source tooling.
<!-- embercache:end -->"""

# Replaced by tools/build_installer.py in the generated standalone installer.
EMBEDDED_FILES = None


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def payload() -> dict[str, str]:
    if EMBEDDED_FILES is not None:
        return dict(EMBEDDED_FILES)
    root = Path(__file__).resolve().parent
    paths = [root / "SKILL.md", root / "LICENSE", root / "scripts/cachectl.py", root / "scripts/benchmark.py", root / "scripts/fingerprint.py", root / "scripts/store.py", root / "scripts/memo.py", root / "scripts/policy.py", root / "scripts/dashboard.py", root / "scripts/share.py", root / "scripts/report.py", root / "scripts/correctness.py", root / "scripts/omp.py", root / "scripts/config.py", root / "scripts/graph.py", root / "dashboard/index.html"]
    paths.extend(sorted((root / "references").glob("*.md")))
    data = {path.relative_to(root).as_posix(): path.read_text(encoding="utf-8") for path in paths}
    if "references/install-tooling.md" not in data:
        raise ValueError("Incomplete source checkout: installation reference is missing")
    return data


def checked_relative(name: str) -> Path:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or not name:
        raise ValueError(f"Invalid packaged path: {name!r}")
    return Path(*path.parts)


def agent_directory(explicit: Path | None) -> Path:
    if explicit is not None:
        return explicit.expanduser().absolute()
    profile = os.environ.get("OMP_PROFILE", os.environ.get("PI_PROFILE", "")).strip()
    if os.environ.get("PI_CONFIG_DIR") or profile not in ("", "default"):
        raise ValueError("Custom OMP root/profile detected. Run `omp config path`, then pass its agent directory with --agent-dir.")
    override = os.environ.get("PI_CODING_AGENT_DIR")
    return Path(override).expanduser().absolute() if override else Path.home() / ".omp/agent"


def reject_symlink(path: Path) -> None:
    for candidate in (path, *path.parents):
        if candidate.is_symlink():
            raise ValueError(f"Refusing a symlinked install/config path: {candidate}. Pass the intended real directory instead.")


def update_rules(text: str, block: str | None) -> str:
    if text.count(BEGIN) != text.count(END) or text.count(BEGIN) > 1:
        raise ValueError("Malformed or duplicate Embercache block in RULES.md; repair it before installing")
    if BEGIN in text:
        start, end = text.index(BEGIN), text.index(END)
        stop = end + len(END)
        if end < start:
            raise ValueError("Reversed Embercache block markers in RULES.md")
        return text[:start] + (block or "") + text[stop:]
    if block is None:
        return text
    separator = "" if not text else ("\n" if text.endswith("\n") else "\n\n")
    return text + separator + block + "\n"


def read_state(target: Path) -> dict | None:
    if not target.exists():
        return None
    marker = target / STATE
    if not marker.is_file() or marker.is_symlink():
        raise ValueError(f"Existing {target} is not managed by this installer; it has been left untouched")
    state = json.loads(marker.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("name") != NAME or not isinstance(state.get("hashes"), dict):
        raise ValueError("Invalid Embercache installation manifest")
    for name in state["hashes"]:
        checked_relative(name)
    return state


def edited_files(target: Path, state: dict | None) -> list[str]:
    if state is None:
        return []
    edited = []
    for name, expected in state["hashes"].items():
        path = target / checked_relative(name)
        reject_symlink(path)
        if not path.is_file() or digest(path.read_bytes()) != expected:
            edited.append(name)
    return edited


def atomic_text(path: Path, text: str) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
        os.chmod(temporary, (path.stat().st_mode & 0o777) if path.exists() else 0o644)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _reject_tree_symlinks(root: Path) -> None:
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Refusing a symlinked rollback path: {path}")


def _rollback(agent: Path, backup_dir: Path, dry_run: bool) -> dict:
    target = agent / "skills" / NAME
    rules = agent / "RULES.md"
    reject_symlink(target)
    reject_symlink(rules)
    root = agent / "embercache-backups"
    reject_symlink(root)
    try:
        root = root.resolve(strict=True)
        backup = backup_dir.expanduser().resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"Invalid rollback backup: {backup_dir}") from exc
    if backup.parent != root:
        raise ValueError("Rollback backup must be a direct child of embercache-backups")
    reject_symlink(backup)
    backup_target = backup / NAME
    backup_rules = backup / "RULES.md"
    reject_symlink(backup_target)
    reject_symlink(backup_rules)
    previous = read_state(backup_target) if backup_target.exists() else None
    if backup_target.exists():
        if previous is None or edited_files(backup_target, previous):
            raise ValueError("Rollback backup is missing or locally edited")
        _reject_tree_symlinks(backup_target)
    restore_rules = backup_rules.read_text(encoding="utf-8") if backup_rules.exists() else None
    state = read_state(target)
    if state is None:
        raise ValueError("No managed Embercache installation to roll back")
    _reject_tree_symlinks(target)
    changed = edited_files(target, state)
    if changed:
        raise ValueError("Locally edited/missing managed files; rollback refused: " + ", ".join(changed))
    old_rules = rules.read_text(encoding="utf-8") if rules.exists() else ""
    update_rules(old_rules, RULE)
    if BEGIN in old_rules:
        actual = old_rules[old_rules.index(BEGIN):old_rules.index(END) + len(END)]
        if actual != state.get("rule", RULE):
            raise ValueError("The managed RULES.md block was edited; rollback refused")

    plan = {"action": "rollback", "changed": True, "dry_run": dry_run,
            "skill_dir": str(target), "rules_file": str(rules),
            "source_backup_dir": str(backup),
            "files": sorted((previous or {}).get("hashes", {})),
            "note": "Rollback restores one verified installer backup and preserves unrelated agent files."}
    if dry_run:
        return plan

    target.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    current_backup = agent / "embercache-backups" / timestamp
    reject_symlink(current_backup)
    current_backup.mkdir(parents=True, exist_ok=False)
    rules_existed = rules.exists()
    if rules_existed:
        shutil.copy2(rules, current_backup / "RULES.md")
    stage = None
    moved_previous = False
    restored = False
    try:
        if backup_target.exists():
            stage = Path(tempfile.mkdtemp(prefix=".embercache-rollback-", dir=target.parent))
            shutil.copytree(backup_target, stage, dirs_exist_ok=True, symlinks=False)
            managed = set(state["hashes"]) | {STATE}
            for path in target.rglob("*"):
                relative = path.relative_to(target).as_posix()
                if relative in managed:
                    continue
                destination = stage / path.relative_to(target)
                if path.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                else:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, destination)
        os.replace(target, current_backup / NAME)
        moved_previous = True
        if stage is not None:
            os.replace(stage, target)
            stage = None
            restored = True
        if restore_rules is None:
            rules.unlink(missing_ok=True)
        else:
            atomic_text(rules, restore_rules)
    except Exception:
        if restored and target.exists():
            shutil.rmtree(target)
        if moved_previous:
            os.replace(current_backup / NAME, target)
        if stage and stage.exists():
            shutil.rmtree(stage)
        if rules_existed:
            atomic_text(rules, old_rules)
        else:
            rules.unlink(missing_ok=True)
        raise
    plan["backup_dir"] = str(current_backup)
    return plan


def perform(command: str, agent: Path, dry_run: bool = False, backup_dir: Path | None = None) -> dict:
    target = agent / "skills" / NAME
    rules = agent / "RULES.md"
    reject_symlink(target)
    reject_symlink(rules)
    if command == "rollback":
        if backup_dir is None:
            raise ValueError("rollback requires --backup-dir")
        return _rollback(agent, backup_dir, dry_run)
    state = read_state(target)
    changed = edited_files(target, state)
    old_rules = rules.read_text(encoding="utf-8") if rules.exists() else ""
    # Validate the block even on status so malformed rules are not ignored.
    update_rules(old_rules, RULE)
    if command == "status":
        return {"name": NAME, "installed": state is not None, "version": state.get("version") if state else None,
                "agent_dir": str(agent), "skill_dir": str(target), "edited_files": changed,
                "rule_present": BEGIN in old_rules,
                "note": "File status only; OMP discovery/filtering must be checked in OMP."}
    if changed:
        raise ValueError("Locally edited/missing managed files; no changes made: " + ", ".join(changed) + ". Preserve your edits in the source repository and rebuild before updating.")
    if BEGIN in old_rules and state is None:
        raise ValueError("Embercache rules exist without a managed skill; inspect them before installing")
    if state and BEGIN in old_rules:
        actual = old_rules[old_rules.index(BEGIN):old_rules.index(END) + len(END)]
        if actual != state.get("rule", RULE):
            raise ValueError("The managed RULES.md block was edited; preserve those edits before updating")
    if command == "uninstall" and state is None:
        return {"changed": False, "message": "Embercache is not installed", "agent_dir": str(agent)}
    data = payload() if command == "install" else {}
    hashes = {name: digest(content.encode("utf-8")) for name, content in data.items()}
    for name in data:
        existing = target / checked_relative(name)
        reject_symlink(existing)
        if state and name not in state["hashes"] and existing.exists():
            if not existing.is_file() or digest(existing.read_bytes()) != hashes[name]:
                raise ValueError(f"New packaged path conflicts with an unmanaged local file: {existing}. No changes made.")
    new_rules = update_rules(old_rules, RULE if command == "install" else None)
    if command == "install" and state and hashes == state["hashes"] and new_rules == old_rules:
        return {"changed": False, "message": "Embercache is already current", "skill_dir": str(target)}
    plan = {"action": command, "changed": True, "dry_run": dry_run,
            "skill_dir": str(target), "rules_file": str(rules), "files": sorted(data),
            "note": "Only the skill and its managed rule change. No tooling, services, model routes or caches are modified."}
    if dry_run:
        return plan
    target.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    backup = agent / "embercache-backups" / timestamp
    reject_symlink(backup)
    backup.mkdir(parents=True, exist_ok=False)
    if rules.exists():
        shutil.copy2(rules, backup / "RULES.md")
    stage = None
    moved_previous = False
    installed_new = False
    try:
        if command == "install":
            stage = Path(tempfile.mkdtemp(prefix=".embercache-stage-", dir=target.parent))
            if target.exists():
                shutil.copytree(target, stage, dirs_exist_ok=True, symlinks=True)
            for old_name in (state or {}).get("hashes", {}):
                if old_name not in data:
                    (stage / checked_relative(old_name)).unlink(missing_ok=True)
            for name, content in data.items():
                destination = stage / checked_relative(name)
                reject_symlink(destination)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(content, encoding="utf-8", newline="")
                os.chmod(destination, 0o755 if name.endswith(".py") else 0o644)
            marker = {"name": NAME, "version": VERSION, "hashes": hashes, "rule": RULE}
            (stage / STATE).write_text(json.dumps(marker, indent=2) + "\n", encoding="utf-8")
        if target.exists():
            os.replace(target, backup / NAME)
            moved_previous = True
        if stage is not None:
            os.replace(stage, target)
            stage = None
            installed_new = True
        atomic_text(rules, new_rules)
    except Exception:
        if installed_new and target.exists():
            shutil.rmtree(target)
        if moved_previous:
            os.replace(backup / NAME, target)
        if stage and stage.exists():
            shutil.rmtree(stage)
        raise
    plan["backup_dir"] = str(backup)
    plan["next"] = "Start a fresh OMP session and check /skill:embercache." if command == "install" else "Tool caches, installed tooling and optional integrations have been retained."
    return plan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "status", "uninstall", "rollback"))
    parser.add_argument("--agent-dir", type=Path, help="OMP agent directory printed by `omp config path`")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--backup-dir", type=Path, help="Backup directory created by an earlier install or uninstall")
    args = parser.parse_args(argv)
    try:
        result = perform(args.command, agent_directory(args.agent_dir), args.dry_run, args.backup_dir)
    except (OSError, ValueError) as exc:
        print(f"Embercache: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
