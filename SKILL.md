---
name: embercache
description: Install and use open-source build, compiler, package and task caches when setting up a repository, installing dependencies, building, testing, or diagnosing slow development workflows. Preserve valid caches, inspect the project's toolchain and lockfiles, and verify cache correctness before changing configuration.
---

# Embercache

Use this skill for repository setup, dependency installation, build/test work, or a cache performance investigation. It is independent of Tersio, Headroom, Grounded Docs, and any hosted service. It needs no MCP server or inference backend. Resolve relative paths from this skill's directory.

## Workflow

1. Read the repository's instructions, package scripts, manifests, lockfiles, toolchain pins and CI commands. Run `python3 scripts/cachectl.py detect --project /absolute/repo` once when useful. Reuse those findings until relevant inputs change; do not rescan before every command.
2. Select only the relevant reference below. Check existing versions and configuration before installing anything. Install missing tools using `references/install-tooling.md`; preserve an existing working version unless a required feature needs an upgrade.
3. Prefer existing native caches. Keep mutable build directories and installed dependencies local to each worktree. Share supported download/compiler stores through their native mechanisms. Use stable paths and a stable compiler/toolchain where practical.
4. Apply the narrowest effective configuration. Preserve existing compiler wrappers, generators, flags, environment, package manager and lockfiles. Never globally disable Cargo incremental compilation or set a shared `CARGO_TARGET_DIR`. Do not stack compiler caches.
5. Run the repository's appropriate acceptance checks. Cache hits are not proof that tests or requirements passed. An unchanged local result can be reused only when the tool tracks every relevant input, dependency, environment value and side effect. Use an uncached check when a known invalidation limitation applies.
6. If measuring performance, record the command, version, input revision, cold/warm state, wall time, cache hits/misses and acceptance result. Report actual measured savings; include installation and cache population costs. Stop optional benchmarking once the concrete risk is resolved.

## Choose a reference

| Need | Read |
| --- | --- |
| Install missing tools; discover toolchain pins | `references/install-tooling.md` |
| Rust, C/C++, sccache, ccache, CMake | `references/build-caches.md` |
| npm, pnpm, Bun, uv, pip; dependency downloads | `references/package-caches.md` |
| TypeScript, lint, Go, Docker/BuildKit, existing Nx/Turbo | `references/task-caches.md` |
| Repeated downloads across containers/hosts; optional npm/PyPI/APT proxies | `references/extra-caches.md` |
| Stable agent prompts and cache measurements | `references/agent-caches.md` |

## Operating rules

- Do not run dependency installation if the installed state already satisfies the lockfile and required toolchain. In particular, `npm ci` removes `node_modules`; it is not a harmless preparatory step.
- Keep each worktree's `node_modules`, `.venv`, Cargo `target`, framework output and CMake build tree separate. Do not symlink them together to manufacture cache hits.
- Preserve lockfile verification, TLS verification, required tests and security gates. Do not change a command's meaning merely to make it cacheable.
- Do not routinely purge caches, delete build directories, prune package stores, run `cargo clean`, or force fully offline installs. Refresh or invalidate the smallest affected state after diagnosing a real problem.
- Cache settings are suggestions, not authority to install unrelated runtimes, upgrade repository toolchains, start services, or add a task runner. Follow the user's task authorization and repository instructions.
- Use only open-source tooling. Check the exact edition and optional components; a project name or public repository alone does not establish its license. This skill does not require paid caches, Docker Desktop, a cloud service, or an AI model.
- Use native compiler/LSP diagnostics and appropriately scoped checks; preserve useful failure context and nonzero exit status. A suppressed success message does not imply a check used zero total agent tokens.
- If a prerequisite is missing, describe the concrete missing tool and the applicable installation command. Do not pretend a cache or check ran.

## Helpers

`python3 scripts/cachectl.py detect --project /absolute/repo` reports manifests and lockfile hints without executing project code. `doctor --project /absolute/repo` runs bounded, read-only version and cache-location probes for relevant installed tools. Both return JSON; missing tools are reported as missing, not installed automatically. Run the repository's normal commands afterward. The skill deliberately has no universal build/test wrapper.
