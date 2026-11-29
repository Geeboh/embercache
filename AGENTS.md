# Working on Embercache

This repository is an independent, MIT-licensed Agent Skill for cache-aware software development. OMP is the first supported installation target. The root `SKILL.md`, `references/`, and `scripts/cachectl.py` are the portable skill. Grounded Docs and Tersio-managed Headroom setup are maintained in a separate companion deliverable, not this repository.

## Constraints

- Keep the skill independent of Tersio, Headroom, Grounded Docs, MCP servers, inference providers, and paid services.
- Keep the always-visible OMP rule short. Put detailed instructions in references loaded only when relevant.
- Preserve the user's package manager, lockfile, toolchain, compiler wrappers, configuration and existing files. Installer operations must be idempotent and provide backups before modifications.
- Never introduce routine cache purges, global shared worktree build directories, blanket offline mode, disabled TLS, skipped correctness gates, or unpinned automatic upgrades.
- Optional Headroom integration must configure the existing runtime managed by Tersio; do not add a second installation or proxy.
- Version-specific CLI flags must be verified against primary upstream documentation/source or the installed executable's help. Record verification scope honestly.
- Helpers use the Python standard library and must not require a model or network for normal tests. No repository command execution during `detect`.

## Development

Use Python 3.10 or newer and Git. There is no npm or pip dependency installation for this repository.

```bash
python3 -m unittest discover -s tests -v
python3 tools/build_installer.py
python3 dist/install_embercache.py --help
```

The generated standalone installer contains the exact portable skill files. Rebuild it after changing those sources; do not hand-edit `dist/install_embercache.py`. Do not commit generated `dist/`, local databases, browser caches, research checkouts, or credentials. Changes to upstream install recipes do not imply the user's host has been upgraded or tested.

Before completing a change, report the behavior changed, why, meaningful checks run, and known limitations. Use local temporary directories for installer tests. Integration tests that install software or start services must be explicit and separate from the default suite.
