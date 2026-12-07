# Coverage

Coverage separates discovery, review, documentation, and evidence freshness.

## Current denominator

The Documenter inventory selected this repository root and the documentation destination `docs`. It found 49 eligible first-party source files and 21 Markdown documentation pages. It found no repository boundaries, unreadable gaps, or configured exclusions.

The 49-file source denominator includes project instructions, release metadata, helper modules, tests, tools, and portable skill references outside the `docs` destination. The 21 documentation pages are reviewed separately.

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
