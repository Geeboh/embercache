# Reference

This page is a compact map of the implemented modules. Signatures below describe the source-level functions that maintainers should inspect; CLI flags remain authoritative in each module's `argparse` setup.

## Installer

`install.py` provides `perform(command, agent, dry_run=False, backup_dir=None)`, `payload()`, `agent_directory(explicit)`, `update_rules(text, block)`, and rollback helpers. It validates package-relative paths, rejects symlinks, detects local edits through recorded hashes, uses backups and staged replacement, and preserves unrelated files.

## Detection and configuration

- `scripts/cachectl.py`: `detect(project)` returns a schema `0.2` envelope. `doctor(project, all_tools=False)` adds bounded tool probes.
- `scripts/config.py`: `migrate(value)` normalizes schema versions. `resolve(defaults, user, project, cli)` returns merged values and winning sources.
- `scripts/policy.py`: `choose(config)` selects fixed or adaptive policy from complete timings.

## Identity and dependency inputs

- `scripts/fingerprint.py`: `capture(project, environment=None)` returns file, environment, toolchain, platform, and digest facts. `compare(before, after)` returns changed inputs and reason codes.
- `scripts/graph.py`: `closure(root, seeds)` follows local Python imports and includes root-level lockfiles.
- `scripts/correctness.py`: `snapshot(root)` hashes regular output files. `compare(clean, cached)` reports file-set and content mismatches.

## Persistence and memoization

- `scripts/store.py`: `put(root, content, quota_bytes=None)` returns a digest; `get(root, digest)` verifies content; `write_manifest(root, name, objects)` normalizes digest references; `gc(root)` removes unreferenced objects.
- `scripts/memo.py`: `key(command, cwd, environment, tool_version)` creates a provenance-sensitive digest. `execute(..., read_only=True)` returns a cached record or runs and records a successful command.

## Measurement and presentation

- `scripts/benchmark.py` records local command timing and output digests.
- `scripts/report.py` loads JSONL history, calculates median and spread, and renders escaped HTML.
- `scripts/dashboard.py` provides local status and timing data; `dashboard/index.html` is the browser surface.

## OMP and sharing

- `scripts/omp.py`: `discover(agent_dir)` performs read-only inspection of one explicit agent directory.
- `scripts/share.py`: `authorize`, `validate_object`, `ShareConfig`, and `ShareHandler` implement loopback-only authenticated object access.

## Generated tooling

- `tools/build_installer.py` embeds the current source payload into `dist/install_embercache.py`.
- `tools/documenter.py` generates an inventory reference into a fresh output directory and refuses replacement unless `--replace` is supplied.
- `tools/release.py` copies `VERSION`, the generated installer, and release status into a fresh checksumed bundle without publishing.
