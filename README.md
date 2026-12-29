# Embercache

**Keep builds and dependencies warm.**

Embercache is an independent, MIT-licensed Agent Skill that teaches a coding agent to install and use appropriate open-source caches without discarding valid work or weakening correctness. OMP is the first supported installation target. The skill itself is portable Markdown plus a small Python helper; it needs no MCP server, inference provider, hosted cache, npm package installation or Python dependency installation.

Version: **0.1.0**. Research reviewed **29 November 2026**. Python **3.10+** runs the installer, helper and tests. Git is needed to clone/develop/publish the source, not to run the standalone installer.

## What it covers

| Layer | Tools and behavior |
| --- | --- |
| Compiler artifacts | sccache for selected Rust builds; ccache/CMake launchers for C/C++ |
| Dependencies | Existing npm, pnpm, Bun, uv, pip and Go stores; lockfile-aware installation |
| Incremental work | Cargo development builds, TypeScript build metadata, Ruff, Vite and Next.js |
| Task outputs | Existing local Nx/Turborepo caches with complete inputs/outputs |
| Containers | Existing BuildKit builder, layer ordering and package-cache mounts |
| Shared downloads, if justified | Optional Verdaccio, devpi-server or an existing apt-cacher-ng proxy |
| Optional speedups | Node module compile cache and a compatible faster linker, only when measured |
| Agent operation | Stable prompt principles, main-agent/subagent awareness and useful measurements |

The skill includes installation recipes for missing tools. It does not install every language ecosystem or automatically change a project. It preserves existing package managers, toolchain pins, compiler wrappers and security/correctness gates. It does not routinely purge caches or share mutable build/install directories across unrelated worktrees.

Grounded Docs and configuration of Headroom already managed by Tersio are supplied separately in the `local-stack-setup` companion. Embercache can be published, built, installed and used without either component.
## Current implementation documentation

The source-grounded documentation library is in [`docs/documenter/README.md`](docs/documenter/README.md). It covers the current helper modules, setup, workflows, operations, security, testing, and contribution boundaries.



## STD-REUSE-01 — executable reuse boundary

Use the existing content-addressed store before a download or regeneration. Set `EMBERCACHE_RESOURCE_ROOT` to an approved private persistent directory (the shared runtime-bootstrap default is `${XDG_CACHE_HOME:-$HOME/.cache}/embercache/resources`). The object layout remains `objects/<first-two-hex>/<sha256>`. Resolve only the requested hash and explicitly discovered candidates, rather than scanning or hashing every historical archive:

```sh
python3 scripts/store.py resolve --root "$EMBERCACHE_RESOURCE_ROOT" --digest "$EXPECTED_SHA256" --candidate /path/to/retained/archive
python3 scripts/store.py put --root "$EMBERCACHE_RESOURCE_ROOT" --file /path/to/verified/archive --expected-sha256 "$EXPECTED_SHA256"
```

Resolve returns a verified reference (exit 0 for hit, 3 for miss); the consumer must have a stable read-only input during use. Put streams and atomically publishes validated content. A cache hit is not release or functional acceptance evidence. Keep referenced assets pinned under existing manifest policy; do not run GC as routine preparation.

Memoizing deterministic, read-only commands requires an explicit complete dependency contract: repeat `--input FILE` for every file dependency, or `--no-inputs` only for a deterministic command with no file or other external state. Missing input declarations run fresh without memoization. Network, time-dependent, hardware, deployment and required test/acceptance operations are not automatically cacheable. Old memo records remain untouched but cannot satisfy the new key. The full child environment is hashed in the key, not printed in provenance; changed content invalidates the evidence.

## Install into OMP

### Install from GitHub

Use Python 3.10 or newer, `curl`, `tar`, and `mktemp`. Each command needs network access and runs trusted code from the moving `main` branch.

```sh
curl -fsSL https://raw.githubusercontent.com/Geeboh/embercache/main/install.sh | sh -s -- install
curl -fsSL https://raw.githubusercontent.com/Geeboh/embercache/main/install.sh | sh -s -- update
curl -fsSL https://raw.githubusercontent.com/Geeboh/embercache/main/install.sh | sh -s -- uninstall
```

`update` installs Embercache if it is absent and does nothing if the installed version is current. Add `--agent-dir "/path/to/agent"` to select an agent directory. Add `--dry-run` to preview changes. Uninstall retains backups, caches, and installed tools.

For Bash automation, set `pipefail` before the pipeline so a `curl` failure is not hidden:

```bash
set -o pipefail
curl -fsSL https://raw.githubusercontent.com/Geeboh/embercache/main/install.sh | sh -s -- install
```

### Install from a source checkout

```bash
python3 install.py install --dry-run --agent-dir "$HOME/.omp/agent"
python3 install.py install --agent-dir "$HOME/.omp/agent"
python3 install.py status --agent-dir "$HOME/.omp/agent"
```

For a custom/profile agent directory, run `omp config path` under that same profile and pass the reported directory explicitly. The installer does not edit `config.yml`, model routes or MCP config. It writes:

- `<agent-dir>/skills/embercache/` — the portable skill and its references/helper.
- A small marked block in `<agent-dir>/RULES.md` — instructs main agents and task subagents to load Embercache for relevant work.
- `<agent-dir>/embercache-backups/<timestamp>/` — previous files when a change is applied.

Current OMP passes sticky `RULES.md` rules to task subagents; it filters `AGENTS.md` context files from them. That is why this installer uses a short rule pointer rather than relying on global `AGENTS.md`. Detailed installation recipes are loaded on demand. This is model guidance, not a shell interception hook or automatic cache server.

Restart OMP at a task boundary, then check:

```bash
omp skill list --json
```

In the interactive agent:

```text
/skill:embercache Inspect this repository's toolchain and caches. Install only missing required tools, then use the appropriate native caches for the task.
```

If discovery fails, inspect the active profile and skill/provider filters (`skills.enabled`, `skills.enablePiUser`, ignored/include/manual skill settings, disabled providers/extensions). Do not replace those settings wholesale. The installer reports file state only; it cannot prove that a particular OMP session loaded the skill. Global scope means this OS user/profile; install explicitly in other profiles if desired.

## Use the helper

From the source checkout:

```bash
python3 scripts/cachectl.py detect --project /absolute/path/to/repo
python3 scripts/cachectl.py doctor --project /absolute/path/to/repo
```

From a default OMP install:

```bash
python3 "$HOME/.omp/agent/skills/embercache/scripts/cachectl.py" detect --project /absolute/path/to/repo
```

`detect` only reads known files at the specified directory, so pass the relevant workspace/package root. It never executes package scripts or recursively scans dependencies. `doctor` adds bounded version/cache-location probes for relevant installed tools. Corepack, rustup and Go automatic toolchain downloads are disabled during those probes. It reports missing/failed tools rather than installing them or reporting a false success. An interpreter-specific pip probe uses the Python running the helper; use the actual project environment for project work.

## Build and develop with Codex

Open this repository as the working directory for Codex. `AGENTS.md` specifies the architecture, constraints and verification commands. No Codex-specific runtime is required to build the artifact: all implementation and verification use open-source Python and Git. Choosing Codex as a development assistant does not make a hosted inference model open source; development and installation can also be performed entirely locally.

```bash
python3 -m unittest discover -s tests -v
python3 tools/build_installer.py
python3 dist/install_embercache.py --help
```

The build creates a self-contained `dist/install_embercache.py`. It embeds only the portable skill files and can be copied to another machine with Python 3.10+. It neither downloads dependencies nor requires this source checkout at installation time. Run it with the same `install`, `status` and `uninstall` commands as `install.py`.

Useful development brief for Codex:

> Read AGENTS.md and SKILL.md. Preserve the standalone, standard-library-only design. Extend only the relevant cache adapter or reference, verify version-specific commands against primary sources, add tests only for concrete behavior risks, run the existing suite, and rebuild the standalone installer. Do not install services or modify my global OMP configuration while developing.

## Publish this repository to GitHub

If received as a Git bundle, clone it first; a bundle is a complete local Git transport, not a hosted repository:

```bash
git clone /path/to/embercache.bundle embercache
cd embercache
```

Create an empty repository named `embercache` in your own GitHub account, then point this clone's `origin` at it and push:

```bash
git remote set-url origin git@github.com:YOUR_ACCOUNT/embercache.git
git push -u origin main
```

If this checkout has no `origin`, use `git remote add origin ...` instead. Publishing is a separate action; no repository or remote has been created on your behalf. GitHub is an optional hosting destination requested by the user, not an open-source runtime dependency; the same repository can be hosted on an open-source forge.

## Updates and removal

Update the source deliberately, review the diff, run tests/build, then rerun the installer. Reinstalling identical content is a no-op. Existing unmanaged same-name skills, symlinked target/config paths, malformed rule blocks and locally edited managed files are refused without replacement. Keep custom changes in the source repository and rebuild; do not let an installer erase them.

```bash
python3 install.py uninstall --dry-run --agent-dir "$HOME/.omp/agent"
python3 install.py uninstall --agent-dir "$HOME/.omp/agent"
```

Removal moves the managed skill to its backup and removes only its marked rule. Package stores, compiler caches, project files and installed utility binaries remain. Backup directories may contain your prior rules; treat them as local configuration, not repository content.

## Verification scope

The standard-library tests exercise installation idempotence, existing-file preservation, local-edit refusal, failure rollback, removal, path checks, nonexecuting project detection and download-suppressed diagnostic probes. Compiler/package commands are source-checked recipes; no throughput claim is made for your hardware. A meaningful cache measurement compares repeated and edited builds, includes setup/warmup cost, and retains the task's acceptance checks.

Primary sources are recorded in each reference. Upstream versions change; inspect installed capabilities before applying newer flags.

