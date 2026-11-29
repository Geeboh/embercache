# Embercache: dependency caches

Use for dependency installation and repeatable environment setup. Preserve the repository's manager/version/lockfile, registry configuration, lifecycle-script trust, and integrity checks. Install only missing tooling with `install-tooling.md`.

## Contents

- Select the existing workflow
- npm
- pnpm and configuration differences
- Bun
- uv and pip
- Go modules
- Inspect and maintain

## Select the existing workflow

Read repository instructions and package-manager pins before lockfile detection. If several lockfiles disagree, inspect the established scripts/workspace rather than choosing the first filename. Keep existing virtual environments and installed dependencies when valid; reinstallation is needed when their inputs change, not at each agent turn.

Share download/content-addressed caches. Keep mutable `node_modules`, `.venv`, and build outputs scoped to the worktree unless the native manager explicitly manages a shared store. Avoid cross-platform/ABI reuse of installed environments. Fast local storage on the same filesystem can permit linking instead of copies.

Inspect only the tools this repository uses:

```bash
npm config get cache
pnpm store path
bun pm cache
uv cache dir
python -m pip cache dir
go env GOMODCACHE GOCACHE
```

Use the project's Python executable rather than an unrelated system pip. Existing locations are the default; global relocation is not required. Do not dump `.npmrc`, full config listings, or environment variables that may contain credentials.

## npm

For an existing compatible `package-lock.json`/`npm-shrinkwrap.json`, when a clean dependency install is needed:

```bash
npm ci --prefer-offline
```

**`npm ci` removes existing `node_modules` before installing.** Reuse a valid dependency tree between tasks; do not repeatedly run `ci` as a preflight. It rejects package/lock mismatches and does not rewrite the lockfile. Preserve the install flags that produced the lockfile, including any project peer-dependency or link settings.

`--prefer-offline` skips staleness checks for cached data but fetches missing data. It does not force an offline build. Use `--offline` only when the cache has been warmed and failure on a miss is acceptable. Preserve audit/security behavior and scripts; do not add `--no-audit`, `--ignore-scripts`, or weakened integrity settings merely for speed.

npm validates cached content and refetches invalid entries. `npm cache verify` can verify/garbage-collect cache content during targeted maintenance. Do not use `npm cache clean --force` as a routine fix. npm's cache is an optimization, not a durable offline package archive.

## pnpm and configuration differences

Use the repository-pinned pnpm and inspect its version:

```bash
pnpm --version
pnpm store path
pnpm install --frozen-lockfile --prefer-offline
```

Keep its content-addressed store persistent. Prefer the same filesystem as projects for hardlink/reflink support; do not relocate a working store solely for directory uniformity. The native store path is more reliable than guessing from `PNPM_HOME`.

For a deliberately warmed CI/container install:

```bash
pnpm fetch
pnpm install --offline --frozen-lockfile
```

`fetch` reads the existing lockfile. Preserve workspace configuration, patches, and the repository's pnpm version. Do not add `--prod` when build tools are devDependencies. Do not use `--force` to mask incompatibility or casually prune during branch changes.

**Configuration is version-sensitive.** Current pnpm documentation places ordinary pnpm settings in `pnpm-workspace.yaml` and global `config.yaml`; `.npmrc` supplies auth/registry/TLS/proxy/local-address settings. Older pnpm versions differ. Current global location discovery:

```bash
pnpm config get globalconfig
```

Use the installed major version's documentation before changing `storeDir`, `cacheDir`, or configuration filenames. Do not blanket write `.npmrc` `store-dir` settings or set `npm_config_store_dir` for every pnpm version. Prefer retaining the existing configuration. If a location change is necessary, merge the documented setting and verify `pnpm store path` afterward.

Preserve `nodeLinker`, hoisting, peer-dependency, package-manager version-management, and build-script approval policy. These affect dependency semantics, not just cache placement. Do not automatically enable a global virtual store or migrate to a newer pnpm major.

## Bun

Use only for the established Bun workflow with its committed compatible lockfile:

```bash
bun --version
bun pm cache
bun install --frozen-lockfile
```

Supported Bun versions also provide `bun ci`, equivalent to the frozen-lockfile install. Confirm an actual lockfile exists rather than treating the flag alone as proof of reproducibility. Preserve the repository's Bun runtime and lifecycle-script trust policy.

Default downloaded-package cache: `~/.bun/install/cache`; `BUN_INSTALL_CACHE_DIR` or the existing `[install.cache]` configuration can set it. Keep caching enabled. Do not switch package managers or invoke migration merely to gain this cache.

Do not routinely `bun pm cache rm`: current Bun clears its global store too, and projects linked into that store may need reinstallation. Version-dependent prune/pack commands are optional maintenance, not baseline setup.

## uv and pip

For a uv repository, retain its interpreter, dependency groups/extras, and project environment:

```bash
uv --version
uv cache dir
uv sync --locked
```

`--locked` asserts that the lockfile stays unchanged and checks freshness. `--frozen` skips that freshness check; use it only when the established workflow intentionally requires this. Preserve extra/group options in the real command. Do not synchronize a different active/shared environment by accident.

uv uses `UV_CACHE_DIR`/`--cache-dir`, otherwise the native user-cache location. Keep cache and environment on the same filesystem for linking. Concurrent readers/writers are supported, with installation locking; still keep each worktree's intended environment separate. Never remove cache entries directly. Use the manager's targeted refresh/rebuild mechanism if a native wheel or dynamic build input is stale.

For pip repositories, keep the existing venv and exact install command, including pinned requirements, constraints, hashes, and approved indexes:

```bash
python -m pip cache dir
python -m pip cache info
# Example only when requirements.txt is the repository's actual install input:
python -m pip install -r requirements.txt
```

pip caches HTTP responses and reusable wheels by default. Do not add `--no-cache-dir`; it causes repeated downloads/builds. Local `pip install .` wheels are not necessarily cached between invocations. A previously cached pure-Python wheel may need targeted rebuilding after optional native build support becomes available. Do not globally purge the cache to address one package.

Ruff/TypeScript/native tool invocations installed as dependencies do not require recompilation merely to run. Add ccache/sccache only when actual C/C++/Rust extension compilation benefits, and integrate through that extension's build system.

## Go modules

Go already provides a persistent module download cache and compiler cache:

```bash
go env GOMODCACHE GOCACHE
go mod download
```

Run downloads only when dependencies need warming; ordinary build/test commands can obtain required modules. Preserve `go.mod`, `go.sum`, toolchain directives, proxy/checksum policy, and private-module configuration. Do not run `go clean -modcache` or weaken `GOSUMDB` to speed installation. See `task-caches.md` for build/test-result semantics.

## Inspect and maintain

Record command duration and native reused/downloaded counts where available. For disk pressure, inspect the chosen cache's size and use the native maintenance command for a specific purpose. Examples include npm cache verification, occasional pnpm store pruning, and uv cache pruning; inspect the installed version first. Current uv pruning can remove centralized project environments, so it is not a harmless every-turn preflight. Avoid running maintenance concurrently with active work when the manager cannot safely coordinate it.

Do not add automatic daily purges. Keep trust/registry domains and user credentials unchanged. No hosted cache, extra MCP schema, or paid account is required for these local caches.

## Primary sources

- npm cache: https://docs.npmjs.com/cli/v11/commands/npm-cache/
- npm ci: https://docs.npmjs.com/cli/v11/commands/npm-ci/
- npm prefer-offline: https://docs.npmjs.com/cli/v11/using-npm/config/
- pnpm: https://pnpm.io/cli/install ; https://pnpm.io/cli/store ; https://pnpm.io/cli/fetch
- pnpm config: https://pnpm.io/settings ; https://pnpm.io/cli/config
- Bun: https://bun.sh/docs/pm/global-cache ; https://bun.sh/docs/pm/cli/install ; https://bun.sh/docs/pm/cli/pm
- uv: https://docs.astral.sh/uv/concepts/cache/ ; https://docs.astral.sh/uv/reference/cli/#uv-sync
- pip: https://pip.pypa.io/en/stable/topics/caching/
- Go: https://pkg.go.dev/cmd/go#hdr-Build_and_test_caching
