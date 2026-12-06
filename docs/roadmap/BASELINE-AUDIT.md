# Embercache baseline audit

**Observed:** 2026-11-29T04:29:55Z
**Worktree:** `main`, 23 commits ahead of `origin/main`

## Scope

This audit compares the proposed roadmap pack with the repository code present at the observed time. It does not treat roadmap text as implementation evidence.

## Current implementation

| Area | Evidence | Observed capability |
| --- | --- | --- |
| Installer | `install.py`, `tests/test_install.py` | `install`, `status`, `uninstall`, and explicit `rollback` commands. Staged writes, backups, dry-run, path confinement, edited-file refusal, symlink checks, and rollback recovery are tested. |
| Standalone artifact | `tools/build_installer.py`, `tests/test_build.py`, `tools/release.py` | A deterministic source-checkout-free installer and a local checksumed release-bundle preparation command. The payload includes cachectl, benchmark, fingerprint, store, memo, policy, report, correctness, OMP, config, dashboard, and share modules. |
| Detection and reporting | `scripts/cachectl.py`, `scripts/benchmark.py`, `scripts/report.py`, `scripts/correctness.py`, related tests | Schema 0.2 detection and doctor results. Schema 0.3 local timing, append-only history, summaries, escaped HTML reports, and clean-versus-cached output comparison. |
| Correctness and storage | `scripts/fingerprint.py`, `scripts/store.py`, `tests/test_fingerprint.py`, `tests/test_store.py` | Schema 0.5 input fingerprints with executable-state comparison and secret-file exclusion. Schema 0.5 offline content-addressed storage includes integrity checks, manifests, and explicit GC. |
| Agent efficiency and policy | `scripts/memo.py`, `scripts/policy.py`, `scripts/config.py`, related tests | Schema 0.7 explicit read-only memoization with effective environment provenance. Schema 0.8 opt-in adaptive policy with a measured net-benefit gate. Schema 2 layered configuration with migration and source explanation. |
| UI and sharing | `scripts/dashboard.py`, `dashboard/index.html`, `scripts/share.py`, related tests | A local dashboard with SSE and an SVG graph. An optional bearer-authenticated object server binds only to numeric loopback addresses. |
| Tests | `tests/` | `python3 -m unittest discover -s tests -q` passed 75 tests in the 2026-11-29 evidence run. |
| Dependencies | source imports, `SKILL.md` | The code uses the Python standard library only. No package manifest or lockfile exists. |

## Repository state

`git status --short --branch` reported:

```text
## main...origin/main
 M README.md
?? .codegraph/
?? CHANGELOG.md
?? SHA256SUMS
?? docs/
?? omp/
?? templates/
```

The roadmap pack is untracked, and `README.md` is modified. This audit does not overwrite those files.

## Metadata discrepancies

- `README.md:1-5` describes a proposed roadmap and says that the repository state must be verified. The repository now contains the v0.2 implementation and later roadmap foundations.
- `CHANGELOG.md` remains an untracked roadmap-pack document and does not describe the current implementation commits.
- `VERSION` is the source release value `0.2.0`. The product has not completed final 1.0 qualification.
- `SHA256SUMS` covers roadmap-pack files, but does not cover the current source, tests, generated artifacts, or new modules.
- `dist/install_embercache.py` is generated and absent from `git status`. Rebuild it with `python3 tools/build_installer.py`.
- `.github/workflows/test.yml` defines Python 3.10 and 3.12 jobs, but hosted execution remains unobserved.

## Roadmap gaps

The repository implements the v0.2 contract, metadata reconciliation, rollback, CI workflow, v0.3 timing measurement, v0.4 input fingerprints, v0.5 local storage and optional authenticated sharing, v0.6 read-only memoization, v0.7 measured policy gating, and the v1 local dashboard foundation. These are foundations, not proof of complete roadmap delivery.

Remaining work includes production quota and concurrent-writer policy, OMP lifecycle actions beyond read-only discovery, trace replay, full adaptive A/B evaluation, support-matrix qualification, complete documentation reconciliation, and release maintenance.

The `documenter` command is now available. Existing roadmap documentation has not been replaced.

## Smallest safe v0.2 slice

The smallest safe v0.2 slice was the additive read-only result contract, followed by version reconciliation, explicit rollback, and CI setup. Those local slices are implemented and committed. Later slices remain gated by the release status report.

Acceptance checks:

1. `python3 -m unittest discover -s tests -q` passes.
2. `python3 tools/build_installer.py` generates the standalone artifact.
3. Temporary standalone install reports version `0.2.0`.
4. `docs/roadmap/RELEASE-STATUS.md` records current gate decisions and blockers.

## Release-gate status

G01 inventory and G02 unit tests have current evidence. G03 integration is PASS with hosted Python 3.10 and 3.12 workflow evidence. G04 and G05 pass in local scope with correctness fixtures, Semgrep, Trivy, and focused security tests. G06-G08 are documented maintainer-approved exceptions. G09 passes in local scope through the merged generated reference. G10 passes with published tag `v0.2.0` and checksumed GitHub release assets.

## Next action

Release `v0.2.0` is published. Future work must address the remaining roadmap gaps before a 1.0 release.
