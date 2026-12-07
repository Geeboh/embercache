# Overview

Embercache is a Python standard-library repository for cache-aware development workflows. The current implementation includes an OMP skill installer, bounded project detection, source and toolchain fingerprints, local content-addressed storage, deterministic dependency discovery, read-only tool-result memoization, correctness comparison, benchmark history, reports, a local dashboard, and loopback-only object sharing.

## What the repository establishes

- `install.py` installs the packaged skill into an explicit or default OMP agent directory.
- `scripts/cachectl.py` detects manifest and lockfile signals without recursive scanning, then optionally probes existing tools without installing or downloading them.
- `scripts/fingerprint.py` hashes eligible project files and selected environment and toolchain facts while excluding known secret paths.
- `scripts/store.py` stores objects by SHA-256 digest, verifies reads and writes, writes manifests, and removes unreferenced objects.
- `scripts/memo.py` records read-only command results with input, environment, tool version, and output digests.
- `scripts/graph.py` builds a path-confined Python import closure.
- `scripts/correctness.py` compares clean and cached output trees by file digest.
- `scripts/benchmark.py` and `scripts/report.py` record and render local measurements.
- `scripts/dashboard.py` and `dashboard/index.html` expose local status and timing data.
- `scripts/share.py` serves digest-addressed objects on a numeric loopback address with bearer authentication.

## What it does not establish

The source does not establish hosted compatibility, cache savings, a LAN deployment contract, production readiness, or completion of the roadmap. Existing benchmark, governance, and release pages contain historical or proposed material and are linked from [coverage](coverage.md) with those boundaries.

## Reader paths

| Goal | Page |
| --- | --- |
| Install the OMP skill | [Setup](02-setup.md) |
| Diagnose a project without mutation | [Workflows](05-workflows.md) |
| Understand persistence and invalidation inputs | [Architecture](04-architecture.md) |
| Review security boundaries | [Security](08-security.md) |
| Prepare a local release bundle | [Operations](07-operations.md) |
| Find a failing check | [Troubleshooting](09-troubleshooting.md) |
