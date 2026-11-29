# Embercache: install the tooling this repository needs

Read this reference when a required executable is missing or incompatible. Reviewed upstream pins: sccache **0.20.1**, uv **0.13.10** (2026-11-29). Preserve a compatible existing installation; these pins do not authorize upgrading repository toolchains.

## Contents

- Detect requirements and existing tools
- Debian/Ubuntu prerequisites
- Rust and sccache
- ccache
- uv and Python
- Node, pnpm, and Bun
- Go and container tooling
- Verify and record
- Open-source components

## Detect requirements and existing tools

Inspect repository instructions, lockfiles, `packageManager`/`engines`, `.tool-versions`, `mise.toml`, `.nvmrc`, `.node-version`, `.python-version`, `pyproject.toml`, `rust-toolchain.toml`, and `go.mod` before choosing versions. Use an existing version manager. Check only relevant executables:

```bash
command -v cargo rustc rustup sccache ccache cc cmake ninja
command -v node npm pnpm bun uv python3 go docker
```

A failing `command -v` means inspect/install that required tool, not that every listed tool is needed. Do not install every ecosystem, migrate package managers, rewrite lockfiles, run unpinned `npx`/`dlx`, or replace existing compiler wrappers. Install linters, TypeScript, and task runners through the repository's declared dependencies.

Use a private prefix when a tool installation must coexist with an existing version:

```bash
omp_tool_root="${XDG_DATA_HOME:-$HOME/.local/share}/embercache-tools"
```

Use absolute executable paths or an explicit `PATH` in each OMP command. Separate shell tool calls do not preserve variables from earlier calls. Avoid editing shell startup files merely to make a one-command tool available.

## Debian/Ubuntu prerequisites

Commands below assume the authorized root host. On another distro, use its package manager. Install only missing packages from this mapping:

| Required capability | Package |
|---|---|
| HTTPS downloads | `ca-certificates`, `curl` |
| Native C/C++ compiler and make | `build-essential` |
| Native dependency discovery | `pkg-config` |
| Project already uses CMake/Ninja | `cmake`, `ninja-build` |
| C/C++ object cache | `ccache` |
| Python environments, if required | compatible `python3`, `python3-venv` |

For example, only after confirming a CMake/C++ project lacks these tools:

```bash
apt-get update
apt-get install --no-install-recommends build-essential pkg-config cmake ninja-build ccache
```

Inspect `apt-cache policy <package>` before adding runtime packages where version compatibility matters. Do not run a system-wide upgrade as part of cache setup.

## Rust and sccache

Prefer an existing working Rust toolchain. Upstream sccache 0.20.1 requires Rust **1.91.0 or newer** to build; the compiler used for a repository may be older. The utility's build toolchain does not need to replace that repository's toolchain.

```bash
rustc --version
cargo --version
rustup toolchain list
```

Run `rustup` commands only if it is installed. If an adequate toolchain already exists, install the missing cache utility into a versioned private prefix:

```bash
omp_tool_root="${XDG_DATA_HOME:-$HOME/.local/share}/embercache-tools"
cargo install sccache --locked --version 0.20.1 --no-default-features \
  --root "$omp_tool_root/sccache/0.20.1"
"$omp_tool_root/sccache/0.20.1/bin/sccache" --version
```

`--no-default-features` omits optional remote-storage backends; local disk caching remains available. Run outside an older repository toolchain override, or explicitly select a compatible installed toolchain.

If rustup exists but the needed utility-build toolchain does not:

```bash
rustup toolchain install 1.91.0 --profile minimal
omp_tool_root="${XDG_DATA_HOME:-$HOME/.local/share}/embercache-tools"
cargo +1.91.0 install sccache --locked --version 0.20.1 --no-default-features \
  --root "$omp_tool_root/sccache/0.20.1"
```

Do not run `rustup default`, create a repository override, or edit `rust-toolchain.toml` for this purpose. If no Rust toolchain exists, first check the distro's `sccache` candidate; a supported packaged utility can avoid installing Rust merely to compile a cache program. If Rust development or the source-build route requires a missing rustup, download the official bootstrap script:

```bash
set -eu
omp_rust_setup=$(mktemp -d "${TMPDIR:-/tmp}/omp-rustup-install.XXXXXX")
curl --proto '=https' --tlsv1.2 --fail --show-error --location \
  https://sh.rustup.rs --output "$omp_rust_setup/rustup-init.sh"
```

Inspect it, then run that same file only when no competing Rust installation needs preserving:

```bash
sh "$omp_rust_setup/rustup-init.sh" -y --no-modify-path --default-toolchain none
export PATH="${CARGO_HOME:-$HOME/.cargo}/bin:$PATH"
rustup toolchain install 1.91.0 --profile minimal
```

Then use the explicit `cargo +1.91.0 install` command above. Install/select the repository's own pinned toolchain separately when building its code; no global default change is needed. Keep download/inspection/execution paths in the same shell scope or repeat the exact paths.

An installed older sccache can remain in use for supported compilation. Check its own help/docs; do not assume it supports the 0.20.1 incremental-cache options. See `build-caches.md` for activation and an isolated hit probe.

## ccache

If missing on Debian/Ubuntu:

```bash
apt-get update
apt-get install --no-install-recommends ccache
ccache --version
```

Use the distro package's supported features. Current upstream documentation is for 4.14.3; installing that exact newest version is not required for ordinary compiler launchers. Do not create global compiler symlinks or replace `CC`/`CXX` automatically.

## uv and Python

Install uv only for a uv repository or another selected tool that needs it. Reuse an existing compatible uv. For a private pinned standalone installation:

```bash
set -eu
omp_tool_root="${XDG_DATA_HOME:-$HOME/.local/share}/embercache-tools"
omp_uv_setup=$(mktemp -d "${TMPDIR:-/tmp}/omp-uv-install.XXXXXX")
curl --proto '=https' --tlsv1.2 --fail --show-error --location \
  https://astral.sh/uv/0.13.10/install.sh --output "$omp_uv_setup/install.sh"
```

Inspect the downloaded official script, then execute that same file:

```bash
UV_UNMANAGED_INSTALL="$omp_tool_root/uv/0.13.10/bin" sh "$omp_uv_setup/install.sh"
"$omp_tool_root/uv/0.13.10/bin/uv" --version
```

Keep these commands in one shell scope or repeat their exact paths in the next tool call. `UV_UNMANAGED_INSTALL` avoids shell-profile modifications and disables self-update for this managed copy. Alternatively, an existing pipx can install a private isolated utility with `pipx install 'uv==0.13.10'`. Avoid `pip --break-system-packages` and global pip writes into distro Python.

For missing Python, prefer the repository's existing manager/pin. A uv-managed interpreter can be installed without replacing system Python:

```bash
# Set from the repository, for example 3.12; do not invent a different project version.
: "${OMP_PYTHON_VERSION:?Set the repository-compatible Python version}"
uv python install "$OMP_PYTHON_VERSION"
```

Preserve the existing `.venv`, extras/groups, and lockfile policy. See `package-caches.md`.

## Node, pnpm, and Bun

Use the repository's existing Node version manager. If Node/npm is missing and compatible distro versions satisfy the project, install them with `apt-get install --no-install-recommends nodejs npm`; otherwise obtain the selected version from the official Node distribution or existing version manager. Check `node --version` and `npm --version`. Do not change OMP's own Bun/Node runtime merely to accelerate another repository.

For a missing pnpm with an existing compatible Node/npm, set `OMP_PNPM_VERSION` to the exact version from `packageManager` (without any integrity suffix), then install privately:

```bash
: "${OMP_PNPM_VERSION:?Set the repository-pinned pnpm version}"
omp_tool_root="${XDG_DATA_HOME:-$HOME/.local/share}/embercache-tools"
npm install --global --prefix "$omp_tool_root/pnpm/$OMP_PNPM_VERSION" \
  "pnpm@$OMP_PNPM_VERSION"
"$omp_tool_root/pnpm/$OMP_PNPM_VERSION/bin/pnpm" --version
```

Honor an existing Corepack/pnpm installation instead of adding a competing shim. Do not assume Corepack ships with every Node release. pnpm major versions differ in runtime requirements and configuration locations; do not default to `@latest`.

For a Bun repository missing Bun, an existing npm can install the repository-compatible version privately:

```bash
: "${OMP_BUN_VERSION:?Set the repository-compatible Bun version}"
omp_tool_root="${XDG_DATA_HOME:-$HOME/.local/share}/embercache-tools"
npm install --global --prefix "$omp_tool_root/bun/$OMP_BUN_VERSION" \
  "bun@$OMP_BUN_VERSION"
"$omp_tool_root/bun/$OMP_BUN_VERSION/bin/bun" --version
```

If Node/npm is absent, use Bun's official platform installer for that selected version; Linux script installation requires `unzip`. Installing Bun is not a prerequisite for caching an npm/pnpm project. Do not migrate lockfiles or relax lifecycle-script trust policy.

## Go and container tooling

Install Go only for a Go repository, honoring its `go`/`toolchain` directives and existing version manager. A compatible Debian/Ubuntu candidate is `golang-go`; otherwise use the official versioned Go distribution. Once Go exists, its build/module caches require no extra service.

Install a container engine only for an independently needed container workflow. Follow the official distro-specific **Linux Docker Engine** installation and Buildx instructions, or the repository's existing open-source engine. Do not install Docker Desktop or add a paid cloud builder. `docker buildx version` verifies the selected Buildx installation. Native caching works without Docker.

## Verify and record

Record the selected executable path/version, installation ownership, and one successful relevant cache check. Keep output terse. Never dump complete environment variables or registry credentials. Preserve a previous installation path for rollback; remove only a setup-owned private prefix when explicitly uninstalling it. Do not purge caches or uninstall shared runtimes automatically.

## Open-source components

These are upstream project licenses; bundled components retain their own notices. All recommended cache operation is local and needs no paid service or cloud account. Reuse tools already installed; this table is not an instruction to install every row.

| Component | Project license and primary source |
|---|---|
| sccache | [Apache-2.0](https://github.com/mozilla/sccache) |
| ccache | [GPL-3.0-or-later](https://ccache.dev/license.html) |
| uv | [MIT OR Apache-2.0](https://github.com/astral-sh/uv#license) |
| npm CLI | [Artistic-2.0](https://raw.githubusercontent.com/npm/cli/latest/LICENSE) |
| pnpm | [MIT](https://raw.githubusercontent.com/pnpm/pnpm/main/LICENSE) |
| Bun | [MIT; linked JavaScriptCore/WebKit include LGPL-2 terms](https://raw.githubusercontent.com/oven-sh/bun/main/LICENSE.md) |
| pip | [MIT](https://raw.githubusercontent.com/pypa/pip/main/LICENSE.txt) |
| Ruff | [MIT](https://raw.githubusercontent.com/astral-sh/ruff/main/LICENSE) |
| TypeScript | [Apache-2.0](https://raw.githubusercontent.com/microsoft/TypeScript/main/LICENSE.txt) |
| ESLint | [MIT](https://raw.githubusercontent.com/eslint/eslint/main/LICENSE) |
| Vite / Next.js | [MIT](https://raw.githubusercontent.com/vitejs/vite/main/LICENSE) / [MIT](https://raw.githubusercontent.com/vercel/next.js/canary/license.md) |
| Node.js / Python | [MIT core](https://raw.githubusercontent.com/nodejs/node/main/LICENSE) / [PSF-2.0](https://docs.python.org/3/license.html) |
| Rust / Go | [MIT and Apache-2.0, plus BSD-like portions](https://github.com/rust-lang/rust#license) / [BSD-3-Clause](https://raw.githubusercontent.com/golang/go/master/LICENSE) |
| CMake / Ninja | [BSD-3-Clause](https://cmake.org/licensing/) / [Apache-2.0](https://github.com/ninja-build/ninja) |
| BuildKit | [Apache-2.0](https://github.com/moby/buildkit) |
| Turborepo / Nx core | [MIT](https://github.com/vercel/turborepo) / [MIT](https://raw.githubusercontent.com/nrwl/nx/master/LICENSE) |
| mold | [MIT](https://github.com/rui314/mold) |

Registry websites and optional hosted services have separate terms; the open-source CLI license does not describe those services. Preserve the project's approved registries. Embercache requires no proprietary cache backend.

## Primary sources

- sccache: https://github.com/mozilla/sccache ; https://github.com/mozilla/sccache/releases/tag/v0.20.1
- Cargo installation: https://doc.rust-lang.org/cargo/commands/cargo-install.html
- rustup: https://rust-lang.github.io/rustup/installation/index.html ; https://rust-lang.github.io/rustup/concepts/toolchains.html
- ccache: https://ccache.dev/manual/latest.html ; https://ccache.dev/license.html
- uv: https://docs.astral.sh/uv/getting-started/installation/ ; https://docs.astral.sh/uv/reference/installer/ ; https://docs.astral.sh/uv/guides/install-python/
- Node: https://nodejs.org/en/download
- pnpm: https://pnpm.io/installation
- Bun: https://bun.sh/docs/installation
- Go: https://go.dev/doc/install
- Docker Engine: https://docs.docker.com/engine/install/
