# Troubleshooting

Use the symptom and the smallest safe diagnostic. Do not delete caches or override validation to make a command pass.

| Symptom | Supported cause or boundary | Diagnostic | Recovery |
| --- | --- | --- | --- |
| Installer says a path is symlinked | Installer refuses symlinked install, config, backup, and managed paths | Inspect the path components without following or replacing user data | Pass the intended real directory or remove the symlink only after preserving its target |
| Installer reports locally edited files | Recorded managed hashes no longer match | Run `python3 install.py status --agent-dir ...` | Preserve the edit and rebuild from the desired checkout; do not force update |
| Rollback is refused | Backup is not a direct child, is edited, or contains symlinks | Check the backup path and installer state | Use an untouched verified backup or keep the current installation |
| `cachectl doctor` reports missing tools | Executable is not on `PATH` or the detected family has no usable tool | Run `cachectl detect` and inspect the reported family | Install or select tooling through the project's own process; Embercache does not install it |
| Memo result is never a hit | Key inputs changed or previous command failed | Compare command, cwd, allowlisted environment and tool version | Re-run with explicit read-only authorization and inspect return code |
| Store returns corrupt object | Stored bytes do not hash to the requested digest | Re-run `store.py get` with the exact digest | Preserve the error; replace the object from a trusted source and review manifests |
| Correctness comparison reports mismatch | Clean and cached output trees differ | Inspect `mismatches` and the named paths | Treat the cache result as untrusted until the cause is resolved |
| Share request returns 401 | Missing or incorrect bearer token | Check the `Authorization` header shape | Use the configured local token; never expose it in logs or docs |
| Share request returns 400 or 404 | Invalid path, size, digest, or missing object | Inspect the response error and object digest | Correct the request or populate the local store from a trusted object |

If a failure depends on a host, filesystem, or remote service not represented in the repository, record it as an unknown rather than inferring behavior.
