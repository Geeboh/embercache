# Architecture

The implementation is a collection of independent, standard-library Python helpers. Data moves through explicit JSON, files, subprocess probes, and local HTTP. There is no central daemon required for the core workflows.

```mermaid
flowchart LR
  I[install.py] --> O[OMP skill and RULES.md]
  C[cachectl] --> D[detected manifests and tool probes]
  F[fingerprint] --> H[input digest]
  G[graph] --> H
  M[memo] --> R[read-only result records]
  S[store] --> A[content-addressed objects]
  B[benchmark] --> L[local history]
  L --> P[report and dashboard]
  A --> X[loopback share]
```

The diagram shows implemented module relationships. It does not imply that one command invokes every module.

## Inputs and outputs

- Detection reads directory entries, a bounded `package.json`, and selected environment variables.
- Fingerprinting reads project files, selected environment variables, Python identity, platform identity, and executable bits.
- Graph analysis parses Python source with `ast` and follows path-confined local modules.
- Memoization runs a caller-authorized read-only command and stores successful results under a digest key.
- The store writes objects under `objects/<first-two-digest-bytes>/<digest>` and manifests under `manifests/<name>.json`.
- The dashboard reads local JSON or history data and emits browser-facing status and SSE updates.
- Sharing reads or writes digest-addressed objects through authenticated loopback HTTP.

## State and lifecycle

Storage and memo records are file-backed. Store writes use an advisory lock, temporary files, atomic replacement, and post-write digest verification. Memo records are written only for successful commands. The share server runs until its process stops. The installer creates backups before replacement and keeps unrelated files in place.

## Boundaries

The main trust boundaries are filesystem paths, packaged relative paths, subprocess commands, environment values, bearer tokens, and HTTP object bytes. Each module validates its own boundary. Cross-module composition remains caller-controlled and is not a single typed application API.

Existing conceptual module diagrams in `docs/architecture/` describe a proposed roadmap architecture. This page documents the current lightweight implementation instead.
