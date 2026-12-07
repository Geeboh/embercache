# Contributing

Make small, source-first changes. Preserve the standard-library core, existing lockfiles and wrappers, and the repository's cache safety rules.

## Before editing

1. Read `AGENTS.md`, `README.md`, and the relevant module and tests.
2. Confirm the working tree and branch.
3. Identify the command or function contract that changes.
4. Keep generated `dist/` output out of manual edits.

## Implement and verify

1. Change the smallest shared implementation point.
2. Update the directly affected test assertions when the contract changes.
3. Run the narrow relevant tests.
4. Run `python3 -m unittest discover -s tests -v` when the change crosses modules.
5. Run `python3 tools/build_installer.py` when packaged source changes.
6. Inspect the generated artifact through its help or the relevant tests.

## Documentation and release evidence

Update source-facing documentation when behavior changes. Keep observed results separate from source-derived instructions. Use [the tracked release status](../roadmap/RELEASE-STATUS.md), [baseline audit](../roadmap/BASELINE-AUDIT.md), and the handoff requirements in the repository's OMP material when present. Do not claim a gate passes without its command output and evidence path.

## Scope boundaries

Do not add routine cache purges, disable TLS or correctness gates, add paid services, silently modify global OMP configuration, or make remote sharing the default. Keep changes local-first and explicit.
