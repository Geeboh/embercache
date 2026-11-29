# Embercache release status

**Observed:** 2026-11-29
**Current version:** `0.2.0`
**Release decision:** BLOCKED. The repository is not a final roadmap release.

## Implemented foundations

- `scripts/cachectl.py` emits additive schema `0.2` results and stable project errors.
- `install.py` supports explicit rollback with backup confinement, edit checks, dry-run, and staged restore.
- `scripts/benchmark.py` records local command timing, output digests, failures, and timeouts without cache-savings claims.
- `scripts/fingerprint.py` records source, lockfile, allowlisted environment, toolchain, platform, and policy inputs.
- `scripts/store.py` provides offline content-addressed objects, manifests, integrity checks, and explicit garbage collection.
- `scripts/memo.py` provides explicit read-only deterministic tool-result memoization with provenance.
- `scripts/omp.py` provides explicit-agent-directory read-only OMP discovery without scanning configuration.
- `scripts/report.py` and `scripts/correctness.py` provide append-only local history, summaries, explicit no-data status, escaped HTML reports, and clean-versus-cached output comparison.
- `scripts/config.py` provides versioned layered settings, source explanation, and schema migration.
- `tools/release.py` prepares checksumed local release bundles without publishing them.
- `scripts/dashboard.py` and `dashboard/index.html` provide a local dashboard with status cards, a timing graph, refresh options, and one-way SSE updates.

## Current evidence

`python3 -m unittest discover -s tests -q` passed 75 tests. `python3 tools/build_installer.py` generated `dist/install_embercache.py`. The generated installer help command passed. `tools/release.py` prepared a checksumed temporary bundle. A temporary standalone install reported version `0.2.0`. The dashboard rendered in a real local browser with no page errors. `./documenter` generated fresh draft reference docs in a temporary directory.

These results prove local behavior only. They do not prove hosted CI, cross-platform compatibility, release safety, cache savings, or final roadmap completion.

## Gate decisions

| Gate | Decision | Evidence or blocker |
| --- | --- | --- |
| G01 Inventory | PASS | `docs/roadmap/BASELINE-AUDIT.md` and this report record current modules and gaps. |
| G02 Unit tests | PASS | 75 tests passed in the final local run. |
| G03 Integration | PASS, local scope | Installer, standalone artifact, cachectl, benchmark, report, correctness, config, OMP discovery, dashboard, store, memo, policy, share, and release-preparation tests passed locally. Hosted integration is not observed. |
| G04 Correctness | UNKNOWN | No clean-build versus cached-output fixture matrix exists. |
| G05 Security | UNKNOWN | Local path, auth, digest, symlink, and rollback tests exist. The complete threat-model matrix is not complete. |
| G06 Performance | UNKNOWN | Benchmark measurement exists. Repeated workload baselines, overhead, uncertainty, and cache savings are not recorded. |
| G07 Compatibility | UNKNOWN | Python 3.10 and 3.12 are declared in CI. Hosted runs and OS, filesystem, OMP, and plugin matrix evidence are unavailable. |
| G08 Operations | UNKNOWN | Local install, rollback, uninstall, and dry-run tests pass. Release update, backup retention, migration, and restore qualification are incomplete. |
| G09 Documentation | FAIL | Existing roadmap documentation still describes a proposed pack. `./documenter` exists, but no replacement was performed. |
| G10 Publication | FAIL | Local release preparation exists, but no final approval, signed release, or publication evidence exists. Do not tag, push, or publish this state as final. |

## Roadmap gaps

The current code provides foundations, not the entire roadmap. Missing or incomplete work includes dependency-closure invalidation, production quota and concurrent-writer policy, OMP lifecycle integration beyond read-only discovery, trace replay, full adaptive A/B evaluation, migrations, support-matrix qualification, complete documentation reconciliation, and release publication.

Remote sharing is a local opt-in boundary only. It is not a qualified LAN service. The dashboard uses SSE because the local data flow is one-way. WebRTC is not needed for this use case.

## External blockers

- `./documenter` is now available and generates fresh draft docs. Existing user documentation remains untouched.
- Hosted GitHub Actions results are unavailable from this worktree.
- Publishing, pushing, and final release approval require an explicit release decision after UNKNOWN and FAIL gates resolve.

## Rollback

The local implementation commits are small and ordered. Revert the feature commit that introduced an unwanted foundation, then run `python3 -m unittest discover -s tests -q`. Do not remove user-owned untracked roadmap files or `.codegraph/` state as part of rollback.

The next safe action is to review the generated documentation draft and resolve the remaining release gates. Replacing the existing roadmap pack remains destructive and requires explicit approval. Keep the release blocked until G04 through G10 have trusted evidence.
