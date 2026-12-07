# Setup

Use this page to prepare a checkout for local development or install the generated Embercache skill into OMP. Commands are source-derived unless marked observed.

## Prerequisites

- Python 3.10 or newer is the repository requirement recorded in `AGENTS.md`.
- Git is required by the repository workflow and Documenter state.
- No npm or pip dependency installation is required by the repository instructions.
- Work from the repository root for the commands below.

The repository uses only Python standard-library modules for its helpers. The source does not declare a virtual-environment or package-manager installation step.

## Install the skill

`install.py` accepts `install`, `status`, `uninstall`, and `rollback`.

```bash
python3 install.py install --agent-dir /path/to/omp-agent
```

The installer rejects symlinked paths, refuses unmanaged or locally edited managed files, writes a backup, stages the replacement, records `.embercache-install.json`, and updates only its managed `RULES.md` block. The explicit `--agent-dir` avoids ambiguity when a custom OMP profile is active.

Use a dry run before a state-changing install.

```bash
python3 install.py install --agent-dir /path/to/omp-agent --dry-run
```

The dry run reports the planned skill directory, rules file, files, and backup intent without changing the target.

## Inspect an installation

```bash
python3 install.py status --agent-dir /path/to/omp-agent
```

Status reports whether the managed installation exists, its version, edited managed files, and whether the managed rules block is present. It does not discover unrelated OMP configuration.

## Rebuild the standalone artifact

```bash
python3 tools/build_installer.py
```

This source-derived command regenerates `dist/install_embercache.py` from `install.py`, the skill, references, helper scripts, and dashboard. `dist/` is generated and ignored by the repository policy.

## Verify the install surface

```bash
python3 dist/install_embercache.py --help
```

This checks argument parsing for the generated artifact. It does not install anything.

## Recovery

Do not remove a locally edited managed file to force an update. Preserve the edit, rebuild from the intended checkout, or use an explicit rollback backup that passes the installer's integrity checks. See [Operations](07-operations.md) for rollback constraints.
