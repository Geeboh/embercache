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

`python3 -m unittest discover -s tests -q` passed 75 tests. `python3 tools/build_installer.py` generated `dist/install_embercache.py`. The generated installer help command passed. A temporary standalone install reported version `0.2.0`. The dashboard rendered in a real local browser with no page errors. `tools/release.py` prepared a checksumed temporary bundle. `./documenter` generated fresh draft reference docs. Hosted GitHub Actions passed Python 3.10 and 3.12 jobs in run `46230741393`.

These results prove local behavior only. They do not prove hosted CI, cross-platform compatibility, release safety, cache savings, or final roadmap completion.

## Gate decisions

| Gate | Decision | Evidence or blocker |
| --- | --- | --- |
| G01 Inventory | PASS | `docs/roadmap/BASELINE-AUDIT.md` and this report record current modules and gaps. |
| G02 Unit tests | PASS | 75 tests passed in the final local run. |
| G03 Integration | PASS | Installer, standalone artifact, cachectl, benchmark, report, correctness, config, OMP discovery, dashboard, store, memo, policy, share, release-preparation, and hosted CI tests passed. |
| G04 Correctness | PASS, local scope | `docs/benchmarks/CORRECTNESS-MATRIX-0.2.json` covers equivalent, changed, missing, and extra output cases. |
| G05 Security | PASS, local scope | Semgrep 1.185.0 returned no findings. Trivy secret and misconfiguration scan returned no findings. Local path, auth, digest, symlink, and rollback tests pass. |
| G06 Performance | EXCEPTION APPROVED | Five-run local baseline is recorded in `docs/benchmarks/LOCAL-BASELINE-0.2.json`. No cache comparison or instrumentation-overhead measurement exists. Maintainer approved this documented exception. |
| G07 Compatibility | EXCEPTION APPROVED | Hosted Python 3.10 and 3.12 jobs passed. OS, filesystem, OMP version, and plugin matrix evidence is unavailable. Maintainer approved this documented exception. |
| G08 Operations | EXCEPTION APPROVED | Local install, rollback, uninstall, dry-run, configuration migration, and release-bundle tests pass. Update retention and restore qualification remain incomplete. Maintainer approved this documented exception. |
| G09 Documentation | PASS, local scope | `./documenter` generated and `docs/generated` was merged without deleting existing roadmap and governance files. |
| G10 Publication | PASS | Git tag `v0.2.0` and GitHub release `https://github.com/Geeboh/embercache/releases/tag/v0.2.0` were published with checksumed assets. |

## Published artifacts

- Release: `https://github.com/Geeboh/embercache/releases/tag/v0.2.0`
- `install_embercache.py`: `01fa7d3c49db3de0438a568d850ce7b2ec256ee615f99de14d3fa592c11f4304`
- `VERSION`: `1f930dd1f133c1f97a94fe3acb8db34372cf4c01ffdb2b3ff4ca72f9494121e9`
- `SHA256SUMS`: `c19646aedef72e347ebb55eeec2aa96ad2ed6ab37f3d0451e20c8d59c818e189`
- `RELEASE-MANIFEST.json`: `49e02b7b7b7c97529889c71670018e4ca702c37d142d0c38f42cf195fda1932d`

## Maintainer approval

On 2026-11-29, the maintainer selected hosted CI first, approved documented exceptions for remaining UNKNOWN gates that do not weaken correctness or safety, and selected checksum-only artifacts because no signing key was provided.

The current code provides foundations, not the entire roadmap. Missing or incomplete work includes dependency-closure invalidation, production quota and concurrent-writer policy, OMP lifecycle integration beyond read-only discovery, trace replay, full adaptive A/B evaluation, migrations, support-matrix qualification, complete documentation reconciliation, and release publication.

Remote sharing is a local opt-in boundary only. It is not a qualified LAN service. The dashboard uses SSE because the local data flow is one-way. WebRTC is not needed for this use case.

- Hosted GitHub Actions run `46230741393` passed Python 3.10 and 3.12 jobs.
- `./documenter` generated and merged reference docs.
- G06-G08 exceptions are recorded above. Checksumed release assets are published. No signing key was provided.

## Rollback

The local implementation commits are small and ordered. Revert the feature commit that introduced an unwanted foundation, then run `python3 -m unittest discover -s tests -q`. Do not remove user-owned untracked roadmap files or `.codegraph/` state as part of rollback.

Release `v0.2.0` is published. Future work must address the remaining roadmap gaps before a 1.0 release.
