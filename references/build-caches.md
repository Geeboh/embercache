# Embercache: native compiler caches

Use for Rust or C/C++ compilation. Install missing tools through `install-tooling.md`. Share compiler-cache storage while keeping each repository/worktree's mutable build output separate.

## Contents

- Environment and capacity
- Rust release builds
- Rust limitations
- Isolated Rust hit probe
- C/C++ compiler launchers
- Verification and maintenance

## Environment and capacity

Preserve existing nonempty settings. When configuring a new cache, supply these defaults in the same shell as the build command:

```bash
: "${SCCACHE_DIR:=${XDG_CACHE_HOME:-$HOME/.cache}/sccache}"
: "${SCCACHE_CACHE_SIZE:=20G}"
: "${CCACHE_DIR:=${XDG_CACHE_HOME:-$HOME/.cache}/ccache}"
export SCCACHE_DIR SCCACHE_CACHE_SIZE CCACHE_DIR
```

Choose capacity from available disk and observed working set. `20G` is an illustrative starting sccache cap; its accepted suffix is a single K/M/G/T, so `20GB` is invalid. ccache accepts `ccache --max-size=20GiB`. Leave default compression enabled and retain correctness checks.

Keep these directories on fast persistent local storage. A local sccache cache supports **one server**; do not run unrelated container/host daemons against the same writable directory. The client starts its server automatically, normally on loopback port 4226. Server environment changes require waiting for active builds to finish, stopping the old server, and allowing a subsequent invocation to restart it. Do not repeatedly restart a shared server from workers.

Do not globally set `RUSTC_WRAPPER`, `RUSTC_WORKSPACE_WRAPPER`, `CARGO_INCREMENTAL`, `CARGO_TARGET_DIR`, `CC`, `CXX`, linker flags, `SCCACHE_BASEDIRS`, or ccache sloppiness. Do not share live `target/` or CMake output trees across unrelated worktrees. Job limits apply per process; coordinate parallel OMP builds to avoid aggregate memory pressure.

## Rust release builds

Check `sccache --version`, `cargo --version`, and the relevant wrapper/profile configuration first. Inspect current/ancestor `.cargo/config.toml`, extensionless `.cargo/config`, and Cargo-home configuration without replacing them. Cargo ignores nested member configs when invoked at a workspace root; extensionless config takes precedence if both names exist.

The wrapper variables are not interchangeable. When both are set, Cargo executes:

```text
RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER RUSTC
```

Do not wrap sccache in itself or silently replace an existing instrumentation wrapper. If wrappers conflict, retain the repository's build while determining a compatible integration.

For a compatible release profile, choose the reviewed sccache executable and preserve normal project arguments:

```bash
omp_sccache=$(command -v sccache)
RUSTC_WRAPPER="$omp_sccache" cargo build --release
"$omp_sccache" --show-stats
```

If installed privately, set `omp_sccache` to its absolute versioned path instead. Add the repository's existing `--locked`, features, targets, and package selections; do not invent different build settings. If release incremental compilation is deliberately enabled, preserve it and select the supported handling below rather than globally disabling it.

For a reviewed persistent project opt-in, merge this key into the existing `[build]` table:

```toml
[build]
rustc-wrapper = "/absolute/path/to/sccache"
```

Never overwrite the file or append a duplicate table. Global Cargo configuration is not required for Embercache to select the appropriate cache.

## Rust limitations

Current sccache **0.20.1** supports `SCCACHE_ALLOW_INCREMENTAL=1` to let incremental crates bypass caching, and `SCCACHE_ALLOW_INCREMENTAL=cache` to opt into caching them. Older distro builds may not support these controls. Prefer native Cargo incremental compilation for the normal development loop until measurements justify a change.

An incremental-cache hit can leave its incremental directory unpopulated, making the next edited build slower. Do not enable incremental caching or `CARGO_INCREMENTAL=0` globally. If caching incremental crates is tested, limit the experiment to the command/profile under review and compare edited-build latency as well as identical rebuilds.

sccache does not cache documented linker-running Rust crate types (`bin`, `dylib`, `cdylib`, `proc-macro`) under the normal path. It does not remove all linking, build-script, or procedural-macro work. `cargo check` is primarily metadata work and is not a good sccache hit demonstration. A compiler-cache hit is not proof that tests ran.

Cross-checkout path normalization is not a universal speedup: `SCCACHE_BASEDIRS` can reuse artifacts embedding another checkout's `CARGO_MANIFEST_DIR` or untracked macro inputs. Keep it off unless the project has evaluated those semantics. Retain each worktree's own target directory.

## Isolated Rust hit probe

Two ordinary builds can be Cargo no-ops, producing no compiler-cache traffic. This probe recompiles a temporary library at the same path, cleaning only its own temporary target directory. Run after installation, not before every task:

```bash
set -eu
omp_probe_sccache=$(command -v sccache)
omp_probe_dir=$(mktemp -d "${TMPDIR:-/tmp}/omp-cache-probe.XXXXXX")
cargo new --lib --vcs none --edition 2021 "$omp_probe_dir/probe"
(
  cd "$omp_probe_dir/probe"
  RUSTC_WRAPPER="$omp_probe_sccache" RUSTC_WORKSPACE_WRAPPER= CARGO_INCREMENTAL=0 \
    cargo build --offline --release --target-dir "$omp_probe_dir/target"
  "$omp_probe_sccache" --show-stats
  cargo clean --target-dir "$omp_probe_dir/target"
  RUSTC_WRAPPER="$omp_probe_sccache" RUSTC_WORKSPACE_WRAPPER= CARGO_INCREMENTAL=0 \
    cargo build --offline --release --target-dir "$omp_probe_dir/target"
  "$omp_probe_sccache" --show-stats
)
printf 'Temporary probe: %s\n' "$omp_probe_dir"
```

Use the absolute private sccache path if necessary. The empty workspace wrapper and disabled incremental setting are confined to this synthetic probe. Expect a library miss followed by a hit; inspect noncacheable reasons if absent. Do not zero global statistics while other workers are using the server. Leave temporary cleanup explicit.

## C/C++ compiler launchers

Use ccache or sccache for a compilation route, never both. ccache is the default recommendation for C/C++; sccache can serve both languages when reducing tool count is more valuable. Neither is a general linker/test-result cache.

For ccache, retain the existing directory and size unless intentionally setting a new budget:

```bash
ccache --version
ccache --show-config
ccache --show-stats
# Only when establishing/updating the chosen cache budget:
ccache --max-size=20GiB
```

CMake supports C/CXX compiler launchers with Makefile/Ninja generators. Merge launchers into the real configure command, preserving its toolchain, generator, feature flags, and build type. Example for a new isolated build directory:

```bash
cmake -S . -B build/cache -G Ninja \
  -DCMAKE_C_COMPILER_LAUNCHER="$(command -v ccache)" \
  -DCMAKE_CXX_COMPILER_LAUNCHER="$(command -v ccache)"
cmake --build build/cache --parallel 4
ccache --show-stats
```

Choose parallelism from the current machine and other workers; 4 is an example, not a host-wide limit. Preserve the actual compiler. Do not add compiler symlinks, `CC='ccache gcc'`, or unsafe hashing options as global policy.

An isolated direct C probe requires a working `cc`:

```bash
set -eu
omp_cc_probe=$(mktemp -d "${TMPDIR:-/tmp}/omp-ccache-probe.XXXXXX")
printf 'int cached_add(int a, int b) { return a + b; }\n' > "$omp_cc_probe/probe.c"
ccache cc -c "$omp_cc_probe/probe.c" -o "$omp_cc_probe/probe.o"
ccache --show-stats
ccache cc -c "$omp_cc_probe/probe.c" -o "$omp_cc_probe/probe.o"
ccache --show-stats
```

The second explicit compiler invocation should hit; it is not a build-system no-op. For unfamiliar toolchains, inspect the reported miss/noncacheable reason before changing correctness settings.

## Verification and maintenance

Record before/after cache requests/hits/misses, actual command exit status, and wall time. Compare both identical rebuilds and a realistic changed build. Retain normal validation for behavior affected by the task.

Routine maintenance should rely on configured size limits. Do not put `cargo clean`, `ccache --clear`, `rm -rf target`, or cache purges in hooks. If disabling caching, remove only the opt-in wrapper/launcher settings. To disable CMake launchers, intentionally reconfigure with empty launcher values and the project's original options; keep its source and output trees. Stop sccache only when other builds are idle. Remove an installed utility only when this setup owns it and uninstalling is requested.

## Primary sources

- sccache: https://github.com/mozilla/sccache
- Release: https://github.com/mozilla/sccache/releases/tag/v0.20.1
- Local cache/server constraints: https://raw.githubusercontent.com/mozilla/sccache/main/docs/Local.md
- Rust limits: https://github.com/mozilla/sccache/blob/main/docs/Rust.md
- Cargo config: https://doc.rust-lang.org/cargo/reference/config.html
- ccache manual: https://ccache.dev/manual/latest.html
- CMake launcher: https://cmake.org/cmake/help/latest/variable/CMAKE_LANG_COMPILER_LAUNCHER.html
