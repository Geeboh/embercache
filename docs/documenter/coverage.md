# Coverage

Coverage separates discovery, review, documentation, and evidence freshness.

## Current denominator

The Documenter inventory selected the repository root `/code/helpers/embercache` and the documentation destination `docs`. It found 57 eligible first-party source files and 19 existing Markdown documentation pages. It found no repository boundaries or unreadable gaps. Nine ignored or generated categories were disclosed, including `dist/`, Python bytecode caches, and CodeGraph database files.

The 57-file source denominator includes project instructions, release material, helper modules, tests, tools, templates, and OMP handoff files outside the `docs` destination. The 19 documentation pages are reviewed separately.

## Review status

The final counts are maintained in `.documenter/inventory.json` and `.documenter/ledger.json`. Declared symbol records are not parser-proven exhaustive. Existing human-written pages remain protected and are mapped as reviewed material rather than silently replaced.

## Topic matrix

| Topic | Page or source | Status |
| --- | --- | --- |
| Repository discovery | [Overview](01-overview.md) and [Setup](02-setup.md) | Complete with source evidence |
| Setup and dependencies | [Setup](02-setup.md) | Complete with source evidence |
| Configuration | [Configuration](03-configuration.md) | Complete with source evidence |
| Architecture and data flow | [Architecture](04-architecture.md) | Complete with source evidence |
| User workflows | [Workflows](05-workflows.md) | Complete with source-derived commands |
| Code reference | [Reference](06-reference.md) | Complete at module level; symbol inventory not exhaustive |
| Operations | [Operations](07-operations.md) | Complete with source evidence |
| Security | [Security](08-security.md) | Complete with bounded controls and limits |
| Troubleshooting | [Troubleshooting](09-troubleshooting.md) | Complete for source-visible failures |
| Testing | [Testing](10-testing.md) | Complete for declared checks; execution evidence separate |
| Contribution | [Contributing](11-contributing.md) | Complete with repository instructions |
| Glossary | [Glossary](12-glossary.md) | Complete for terms used here |
| Evidence and unknowns | [Evidence](evidence.md) and [Unknowns](unknowns.md) | Complete with explicit gaps |
