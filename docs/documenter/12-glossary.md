# Glossary

| Term | Meaning in this repository |
| --- | --- |
| CAS | Content-addressed storage. `scripts/store.py` names objects by SHA-256 digest. |
| Digest | A lowercase hexadecimal SHA-256 value used to identify content. |
| Fingerprint | A structured digest of project files, selected environment values, toolchain, platform, and policy inputs. |
| Memo | A provenance-keyed record of a read-only command result. |
| OMP | Oh My Pi, the host integration target for the Embercache skill. |
| Project root | The directory explicitly supplied to a helper for path-confined discovery or storage. |
| Rules block | The marked Embercache section in an OMP `RULES.md` file. |
| Store root | The directory containing `objects`, `manifests`, and the store lock. |
| Source-derived | A command or explanation read from current implementation, not executed during this run. |
| Observed | A result produced by an executed command with its environment and output recorded. |
