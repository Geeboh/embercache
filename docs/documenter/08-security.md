# Security

This page describes implemented checks and their limits. It does not certify the project as secure.

## Filesystem paths

Packaged paths reject absolute paths, `..`, backslashes, and empty names. Store roots, installer targets, backups, and OMP agent directories reject symlinked paths. The graph resolver keeps imports inside the selected project root. The installer validates managed hashes before replacing or rolling back files.

## Integrity

Store objects are addressed by SHA-256 and verified on write and read. Manifests accept only one-level `.json` names and normalized 64-character lowercase digests. Memo output records contain hashes for stdout and stderr. Correctness comparison uses content hashes and explicit missing, extra, and changed outcomes.

## Secrets and environment

Fingerprinting excludes known secret filenames and selected generated directories. It records a small allowlist of build-related environment variables when present. This is a bounded exclusion list, not a general secret scanner. Do not place credentials in commands, examples, reports, or documentation.

## Subprocesses

`cachectl.doctor` uses existing executables and disables automatic package-manager and toolchain downloads for probes. `memo.execute` requires an explicit `read_only=True` argument before it can run a command. The helper does not make arbitrary commands safe; callers must choose the command and working directory.

## Local HTTP sharing

The share server requires a nonempty bearer token, binds only to a loopback IP address, validates object digests, limits object bodies to 10 MiB, and returns authorization or validation errors without exposing object content. It uses HTTP, not TLS, so it is intended for the local host only.

## Remaining risk

The source does not establish protection against every secret filename, malicious input to every caller-composed command, multi-user local access, or LAN exposure. Review [the tracked release status](../roadmap/RELEASE-STATUS.md) and [baseline audit](../roadmap/BASELINE-AUDIT.md) for bounded evidence and unresolved qualification.
