# Operations

This repository's operational behavior is local and file-oriented. No service manager, deployment manifest, or remote release API is implemented in the source tree.

## Install, update, uninstall

Use the installer with an explicit agent directory when the OMP profile is custom. Inspect with `status` before and after changes. Use `--dry-run` for a plan. The installer creates a timestamped backup and refuses updates when managed files or the managed rules block were edited.

```bash
python3 install.py status --agent-dir /path/to/omp-agent
python3 install.py install --agent-dir /path/to/omp-agent --dry-run
python3 install.py install --agent-dir /path/to/omp-agent
python3 install.py uninstall --agent-dir /path/to/omp-agent
```

`uninstall` moves the entire managed skill directory into the timestamped backup, including any files present there, and removes the managed rules block. It does not alter unrelated agent files, caches, project files, or installed utilities.

## Rollback

Rollback requires `--backup-dir` pointing to a direct child of `embercache-backups`. The backup and current installation must be unedited and free of symlinks. The implementation preserves unrelated files while restoring the managed installation and rules file.

```bash
python3 install.py rollback --agent-dir /path/to/omp-agent --backup-dir /path/to/omp-agent/embercache-backups/TIMESTAMP
```

## Release preparation

Build the installer first. Then provide a release-status page and prepare an output directory that does not already exist.

```bash
python3 tools/build_installer.py
python3 tools/release.py --root . --output /path/to/new-release-bundle
```

The bundle contains `VERSION`, `install_embercache.py`, `RELEASE-STATUS.md`, `SHA256SUMS`, and `RELEASE-MANIFEST.json`. The manifest records test and build commands as verification requirements and states that publication remains blocked until release gates and approval pass.

## Backups and cleanup

Store garbage collection removes unreferenced objects. Installer backups remain under the agent directory until an operator decides they are no longer needed. The repository does not implement automatic backup retention or remote backup restoration.

## Operational unknowns

Cross-platform filesystem behavior, hosted CI behavior, and remote sharing qualification require external evidence. See [unknowns](unknowns.md) and the existing governance pages.
