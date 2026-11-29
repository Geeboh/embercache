# Embercache baseline audit

**Observed:** 2026-11-29T01:53:25Z
**Worktree:** `main`, tracking `origin/main`

## Scope

This audit compares the proposed roadmap pack with the repository code present at the observed time. It does not treat roadmap text as implementation evidence.

## Current implementation

| Area | Evidence | Observed capability |
| --- | --- | --- |
| Installer | `install.py:126-226` | `install`, `status`, and `uninstall` commands. Installation is staged, backed up, atomic for text rules, and refuses edited or symlinked managed paths. |
| Standalone artifact | `tools/build_installer.py:1-19`, `tests/test_build.py:13-37` | Generates `dist/install_embercache.py` from the source checkout. The test checks deterministic output and source-checkout-free installation. |
| Project detection | `scripts/cachectl.py:42-78`, `tests/test_cachectl.py:14-85` | Detects supported manifest files in the named directory and now emits an additive schema 0.2 envelope with project, manifest, lockfile, local-state, wrapper, and warning fields preserved. |
| Tool probes | `scripts/cachectl.py:81-106`, `tests/test_cachectl.py:47-92` | `doctor` probes detected tool families without automatic downloads or installation and emits the same envelope. Missing, failed, timed-out, and successful probes keep separate statuses. |
| Tests | `tests/test_install.py`, `tests/test_build.py`, `tests/test_cachectl.py` | The focused v0.2 check passed 25 tests in 0.265 seconds across cachectl, standalone generation, and installer safety. |
| Dependencies | `SKILL.md:6-17`, source imports | Core tooling uses the Python standard library. No package manifest or lockfile exists. |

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

- `README.md:1-5` describes a proposed roadmap and says the repository state must be verified. The repository already contains the 0.1.0 installer and cache tooling.
- `CHANGELOG.md:3-4` labels the roadmap pack `1.0.0` and says no repository implementation is included. The implementation contains `VERSION = "0.1.0"` in `install.py:15`.
- The roadmap targets 0.2 as the first implementation release. No package manifest, version file, release configuration, or CI workflow declares a repository release version.
- `SHA256SUMS` covers the roadmap pack, but does not cover `SKILL.md`, `install.py`, `scripts/cachectl.py`, `tools/build_installer.py`, or `tests/`.
- `SHA256SUMS` matches the observed `README.md` and `CHANGELOG.md` bytes. No checksum claim is made for files outside that list.
- The generated `dist/install_embercache.py` is present in the worktree but `dist/` is not listed by `git status`, so its tracked or ignored state needs explicit review before release work.

## Roadmap gaps

The v0.2 slice now defines an additive JSON envelope for `detect` and `doctor` and stable JSON errors for invalid or missing projects. `status`, `explain`, and `benchmark` remain deferred because the repository has no cache state, evidence model, or measurement history. No adapter module or CI workflow exists yet. Installer status remains limited to installer files and does not check OMP discovery.

Later roadmap modules are proposed only. No implementation was found for measurement history, build fingerprints, dependency invalidation, content-addressed storage, shared cache service, agent-result caching, adaptive policies, or dashboard support.

## Smallest safe v0.2 slice

Complete T02.1 baseline inventory and metadata reconciliation, then add the smallest read-only v0.2 contract. The implemented contract has no cache mutation, network access, or installer behavior change.

Acceptance checks:

1. `python3 -m unittest discover -s tests -v` remains green.
2. `python3 -m unittest tests.test_cachectl tests.test_build tests.test_install -v` passes the changed behavior and callers.
3. `python3 tools/build_installer.py` preserves the cachectl contract in the standalone artifact.
4. The selected contract, documentation, checksum scope, and README claims agree before release.

## Release-gate status

G01 has the inventory artifact in this file. G02 is supported by the 30-test local result. `.github/workflows/test.yml` now defines the hosted test gate for Python 3.10 and 3.12, but hosted execution is unobserved here. Correctness comparison, security review, compatibility matrix, operations evidence, documentation reconciliation, and publication approval remain pending.

## Next action

Define the canonical release version and finish the remaining v0.2 contract and operations work. Do not publish or push a release until all mandatory gates have current evidence and maintainer approval.
