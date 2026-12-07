# Embercache release status

**Observed:** 2026-12-07
**Current version:** `0.2.1`
**Release decision:** PATCH RELEASE PUBLISHED. The 1.0 roadmap remains blocked.

## Implemented foundations

- `scripts/cachectl.py` emits additive schema `0.2` results and stable project errors.
- `install.py` supports explicit rollback with backup confinement, edit checks, dry-run, and staged restore.
- `scripts/benchmark.py` records local command timing, output digests, failures, and timeouts without cache-savings claims.
- `scripts/fingerprint.py` records source, lockfile, allowlisted environment, executable state, toolchain, platform, and policy inputs while excluding known secret files.
- `scripts/store.py` provides offline content-addressed objects, manifests, integrity checks, and explicit garbage collection.
- `scripts/memo.py` provides explicit read-only deterministic tool-result memoization with effective environment provenance.
- `scripts/omp.py` provides explicit-agent-directory read-only OMP discovery without scanning configuration.
- `scripts/report.py` and `scripts/correctness.py` provide append-only local history, summaries, explicit no-data status, escaped HTML reports, and clean-versus-cached output comparison.
- `scripts/config.py` provides versioned layered settings, source explanation, and schema migration.
- `tools/release.py` prepares checksumed local release bundles without publishing them.
- `scripts/dashboard.py` and `dashboard/index.html` provide a local dashboard with status cards, a timing graph, refresh options, and one-way SSE updates.

## Current evidence

The 2026-12-07 patch verification passed 86 tests. `python3 tools/build_installer.py` generated `dist/install_embercache.py`. The generated installer help command passed. The 2026-11-29 `0.2.0` evidence run passed 75 tests. Hosted GitHub Actions for the pushed patch commit passed Python 3.10 and 3.12 jobs in run `47719789338`.

These results prove local behavior only. They do not prove hosted CI, cross-platform compatibility, release safety, cache savings, or final roadmap completion.

## Gate decisions

| Gate | Decision | Evidence or blocker |
| --- | --- | --- |
| G01 Inventory | PASS | `docs/roadmap/BASELINE-AUDIT.md` and this report record current modules and gaps. |
| G02 Unit tests | PASS | 86 tests passed in the 2026-12-07 patch verification. |
| G03 Integration | PASS | Installer, standalone artifact, cachectl, benchmark, report, correctness, config, OMP discovery, dashboard, store, memo, policy, share, release-preparation, and hosted CI tests passed. |
| G04 Correctness | PASS, local scope | `docs/benchmarks/CORRECTNESS-MATRIX-0.2.json` covers equivalent, changed, missing, and extra output cases. |
| G05 Security | PASS, local scope | Semgrep 1.185.0 returned no findings. Trivy secret and misconfiguration scan returned no findings. Local path, auth, digest, symlink, and rollback tests pass. |
| G06 Performance | EXCEPTION APPROVED | Five-run local baseline is recorded in `docs/benchmarks/LOCAL-BASELINE-0.2.json`. No cache comparison or instrumentation-overhead measurement exists. Maintainer approved this documented exception. |
| G07 Compatibility | EXCEPTION APPROVED | Hosted Python 3.10 and 3.12 jobs passed. OS, filesystem, OMP version, and plugin matrix evidence is unavailable. Maintainer approved this documented exception. |
| G08 Operations | EXCEPTION APPROVED | Local install, rollback, uninstall, dry-run, configuration migration, and release-bundle tests pass. Update retention and restore qualification remain incomplete. Maintainer approved this documented exception. |
| G09 Documentation | PASS, local scope | `./documenter` generated and `docs/generated` was merged without deleting existing roadmap and governance files. |
| G10 Publication | PASS | GitHub release `v0.2.1` was published with checksumed assets after remote checks passed. |

## Published artifacts for v0.2.1

- Release: `https://github.com/Geeboh/embercache/releases/tag/v0.2.1`
- `install_embercache.py`: `4a275b4611829cf1c77522e5646349fabc64e4bf0bc884fe7248ae5952ade3fd`
- `VERSION`: `71015c979ccb0fc8a0be7ca0ae83046ab045cdc2c8faa09fb2f0f7e440f9b4a6`
- `SHA256SUMS` and `RELEASE-MANIFEST.json`: attached release assets. Verify them against the published `SHA256SUMS` file.

## Maintainer approval

On 2026-11-29, the maintainer selected hosted CI first, approved documented exceptions for remaining UNKNOWN gates that do not weaken correctness or safety, and selected checksum-only artifacts because no signing key was provided.

The current code provides foundations, not the entire roadmap. Missing or incomplete work includes production quota and concurrent-writer policy, OMP lifecycle integration beyond read-only discovery, trace replay, full adaptive A/B evaluation, migrations, support-matrix qualification, and complete documentation reconciliation.

Sharing is loopback-only HTTP and is not a qualified LAN service. The dashboard uses SSE because the local data flow is one-way. WebRTC is not needed for this use case.

- Hosted GitHub Actions run `46230741393` passed Python 3.10 and 3.12 jobs.
- `./documenter` generated and merged reference docs.
- G06-G08 exceptions are recorded above. Checksumed release assets are published. No signing key was provided.

## Rollback

The local implementation commits are small and ordered. Revert the feature commit that introduced an unwanted foundation, then run `python3 -m unittest discover -s tests -q`. Do not remove user-owned untracked roadmap files or `.codegraph/` state as part of rollback.

Release `v0.2.0` is published. Future work must address the remaining roadmap gaps before a 1.0 release.
