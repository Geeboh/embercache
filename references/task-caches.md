# Embercache: native incremental work and task caches

Use after identifying the repository's real scripts and bottleneck. Keep existing versions, outputs, and validation semantics. Prefer native local caches before adding another service or task runner.

## Contents

- TypeScript
- ESLint and Ruff
- Vite and Next.js
- Go
- BuildKit container builds
- Existing Turborepo/Nx repositories
- Optional Node compilation cache and linker changes
- Measure correctness and speed

## TypeScript

Inspect the relevant tsconfig and existing build script. `incremental` retains graph information in `.tsbuildinfo`; project references/`tsc --build` may already provide the intended incremental workflow. Do not override a framework-owned configuration blindly.

Where compatible and useful, merge into the existing configuration:

```json
{
  "compilerOptions": {
    "incremental": true,
    "tsBuildInfoFile": ".cache/tsc/typecheck.tsbuildinfo"
  }
}
```

Choose a different metadata file for each tsconfig/build mode, keep it ignored in the worktree, and run the project-local script/compiler. Do not globally install or upgrade TypeScript. Repeated command time and preserved metadata verify the effect; do not clean output before each build. Metadata may be deleted for a targeted diagnosis, but is not runtime code or a complete test-result cache.

## ESLint and Ruff

For file-local ESLint rules, caching can avoid repeated work. Preserve the current file selection, rules, and runner; append equivalent flags only when appropriate:

```bash
./node_modules/.bin/eslint . --cache --cache-strategy content --cache-location .cache/eslint/
```

Content strategy avoids cache misses caused only by Git-changing mtimes. A directory cache location (trailing slash) produces a working-directory-specific filename. Keep independent configurations/writers separate.

**Do not globally enable this for typed/import-sensitive lint.** ESLint's per-file cache does not track cross-file dependencies. `content` does not fix that limitation; typescript-eslint explicitly does not recommend `--cache`. Retain uncached authoritative lint for these rules, or use a task cache with complete dependency inputs. Never weaken lint rules to improve hit rates. An uncached invocation deletes the default `.eslintcache`; an alternate location controls that default-file behavior.

Ruff already caches under `.ruff_cache`. Keep its project-pinned invocation and cache; do not routinely pass `--no-cache`. `RUFF_CACHE_DIR` overrides the default, but explicit `cache-dir` configuration wins. No additional compiler cache or global Ruff installation is required to execute a prebuilt tool.

## Vite and Next.js

Vite's default cache is `node_modules/.vite` (or `.vite` without package.json). It stores prebundled dependencies and other native cache files. Keep it persistent, reuse a suitable running dev server, and avoid `--force` or deletion during ordinary starts. This cache does not mean the entire production build is cached.

Next.js retains build cache in `.next/cache`. Preserve it between builds and in a compatible existing CI cache configuration. Keep live output directories distinct per worktree/configuration; do not run independent workers against one writable `.next` tree. Avoid deleting `.next` before every build. Application data caching/ISR behavior is separate and must not be changed as a build-speed optimization.

Use existing scripts such as `npm run build`; do not replace Vite/Next versions or add a hosted provider to obtain local caches.

## Go

Native Go build caching supports concurrent Go commands and tracks Go source/compiler/options changes:

```bash
go env GOCACHE GOMODCACHE
go build ./...
go test ./...
```

Keep the actual project flags/package selections. The cache is already on by default; do not add sccache for the Go compiler or change global `go env -w` settings merely to relocate it.

Go can reuse successful package test results. When actual re-execution is required, such as checking external service state, use the relevant fresh test command:

```bash
go test -count=1 ./...
```

Do not disable test caching universally. The build cache does not detect changes to external C libraries used through cgo; after such a known change, rebuild affected packages using the documented `-a`/cache-reset procedure. Routine `go clean -cache`, `-modcache`, or `-testcache` is counterproductive.

## BuildKit container builds

Use only for an existing/required container workflow. BuildKit and Linux Docker Engine/Moby are open source; no Docker Desktop, paid cloud builder, or remote account is required. Preserve the existing builder and pinned base images. A different builder has a different native cache.

Start with small build contexts, a correct `.dockerignore`, and dependency-manifest copies before frequently edited source. A package-cache mount can retain downloads even when the install layer must rerun. Example fragment inside the existing image/user layout:

```dockerfile
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --prefer-offline
COPY . .
RUN npm run build
```

Use the actual install user's cache path. Preserve required workspace manifests, patches, scripts, security settings, and lockfile semantics; a monorepo may need more files before installation. Do not copy host `node_modules` or cache secrets into image layers. Keep installed dependencies outside the cache mount when they are needed in the resulting image.

Apt cache mounts require exclusive coordination:

```dockerfile
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install --no-install-recommends -y <required-package>
```

Replace the placeholder with the image's actual required package and retain its cleanup policy. Do not apply one mount policy to every manager. In particular, unrelated sccache daemons must not concurrently share a writable local disk cache. BuildKit layer caches and cache-mount contents are different; external cache export does not automatically imply that every mutable cache mount is exported.

Verify the existing builder with `docker buildx version` and inspect `CACHED` steps from a build using `--progress=plain`. Retain the actual image output/load/push behavior; do not publish an image to test caching. Native local builder storage is enough initially. Do not put `docker builder prune`/`buildx prune` in automatic hooks.

## Existing Turborepo/Nx repositories

Use the repository-local task runner if it already exists. Native local task caches can restore complete deterministic results. Verify source/config/lockfile/runtime/environment inputs and emitted outputs before trusting them. Cacheable tasks must produce the same outputs from the same inputs.

Do not cache deployments, external side effects, or tests whose backend/service state is outside the declared inputs. Cached logs are previous execution output, not evidence of a fresh test run. Keep cached iteration separate from any specifically required fresh validation.

Turborepo stores local results in `.turbo/cache`. Current versions automatically share through Git worktrees; outputs containing absolute checkout paths can therefore require explicit per-worktree `cacheDir` isolation. Preserve the actual installed version's behavior and `outputs`, inputs, and environment declarations.

Nx stores/replays output files, logs, and task hashes; its input definitions include files/environment/runtime inputs. Preserve inferred outputs and existing project settings. Nx core local caching does not require Nx Cloud. Do not run `turbo login`, `turbo link`, or add paid remote services to enable local caches. Do not introduce either task runner into a small repository without a measured need.

## Optional Node compilation cache and linker changes

When repeated Node CLI startup is a measured bottleneck and the installed Node supports it, opt in for the relevant command:

```bash
NODE_COMPILE_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/node-compile" npm run build
```

This caches V8 module compilation, not npm packages, TypeScript semantic analysis, or whole task results. First startup may become slower; repeated unchanged graphs can improve. Node versions keep separate entries. Do not globally change the repository's runtime for this feature. For accurate V8 coverage, use `NODE_DISABLE_COMPILE_CACHE=1` on the coverage command; upstream warns that cached modules can reduce coverage precision.

If native linking dominates after object caching, consider the MIT-licensed `mold` or the existing LLVM linker as a project-specific experiment. Clang and GCC >=12.1 support `-fuse-ld=mold`; older GCC differs. Preserve cross-compilation, sanitizer, and linker-script requirements. Merge existing Rust/CMake flags instead of replacing them. Do not set global `RUSTFLAGS`, `LDFLAGS`, or the system linker, and do not promise upstream benchmark multipliers on this hardware.

## Measure correctness and speed

Compare representative repeated and edited builds using the same command, inputs, and concurrency. Record native hit/reuse indicators and wall time. Keep required tests meaningful; neither a cache hit nor a no-op build proves that behavior was freshly exercised. Only expand testing to resolve a specific remaining correctness risk.

Prefer keeping working caches to scheduled purges. Use native size/garbage-collection policies and targeted invalidation for a diagnosed stale input. Add no MCP tools solely for these deterministic local operations.

## Primary sources

- TypeScript: https://www.typescriptlang.org/tsconfig/incremental.html ; https://www.typescriptlang.org/tsconfig/tsBuildInfoFile.html
- ESLint: https://eslint.org/docs/latest/use/command-line-interface#--cache-strategy
- Cross-file lint limitation: https://typescript-eslint.io/troubleshooting/faqs/eslint/#can-i-use-eslints---cache-with-typescript-eslint
- Ruff: https://docs.astral.sh/ruff/settings/#cache-dir
- Vite: https://vite.dev/config/shared-options.html#cachedir
- Next.js: https://nextjs.org/docs/app/guides/ci-build-caching
- Go: https://pkg.go.dev/cmd/go#hdr-Build_and_test_caching
- BuildKit: https://github.com/moby/buildkit ; https://docs.docker.com/build/cache/optimize/
- Turborepo: https://turborepo.dev/docs/crafting-your-repository/caching
- Nx: https://nx.dev/docs/features/cache-task-results ; https://nx.dev/docs/kb/configure-inputs ; https://nx.dev/docs/kb/configure-outputs
- Node: https://nodejs.org/api/module.html#module-compile-cache
- mold: https://github.com/rui314/mold
