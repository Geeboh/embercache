# Unknowns

These questions remain unresolved because the repository does not establish them locally. They are not hidden by the documentation pages.

## U-ENV-001. Supported host matrix

**Question.** Which operating systems, filesystems, Python patch versions, and OMP profiles are supported in practice?

**Why it matters.** Installer atomic replacement, file locking, symlink behavior, and subprocess probes can vary by host.

**Resolution.** Run the declared tests and installer checks on an authorized matrix. Record exact versions, filesystem type, commands, exit codes, and observed differences.

## U-RUNTIME-002. Remote sharing qualification

**Question.** Is the loopback share implementation ever intended for LAN or multi-user use?

**Why it matters.** The implementation uses HTTP and loopback-only binding. Extending its scope would require transport, authentication, authorization, and threat-model evidence.

**Resolution.** Keep it local unless a separate design and security review establishes a supported remote boundary.

## U-PERF-003. Cache benefit and overhead

**Question.** Does using these helpers improve end-to-end build time for supported workloads?

**Why it matters.** The repository records local measurements but source code alone cannot establish savings or overhead.

**Resolution.** Run the documented benchmark methodology with clean and cached workloads, repeat measurements, and retain command, environment, output, and uncertainty records.

## U-DOC-004. Historical release claims

**Question.** Which existing release-status assertions remain current outside the source tree?

**Why it matters.** Human-written release pages include hosted CI, publication, approval, and security-scan claims that current code cannot verify.

**Resolution.** Reconcile each claim against retained release artifacts, CI records, and maintainer evidence. Keep unsupported claims labeled historical or unverified.
