# Workflows

Use these workflows to compose the implemented helpers without assuming that a cache hit proves correctness or savings.

## Diagnose a project

1. Set the project path.
2. Run detection.
3. Review the JSON manifest and lockfile signals.
4. Run `doctor` only when tool versions are useful for the diagnosis.
5. Treat missing tools, failed probes, and empty `evidence` arrays as report data, not installation requests.

```bash
python3 scripts/cachectl.py detect --project /path/to/project
python3 scripts/cachectl.py doctor --project /path/to/project
```

## Capture and compare inputs

```bash
python3 scripts/fingerprint.py fingerprint --project /path/to/project > before.json
python3 scripts/fingerprint.py fingerprint --project /path/to/project > after.json
python3 scripts/fingerprint.py compare --before before.json --after after.json
```

Fingerprinting excludes known secret filenames and directories such as `.git`, `dist`, and `__pycache__`. It still records selected environment variables when present. Do not treat the exclusion list as complete secret detection.

## Store and verify an object

```bash
python3 scripts/store.py put --root /path/to/store --file /path/to/object
python3 scripts/store.py get --root /path/to/store --digest 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
python3 scripts/store.py gc --root /path/to/store
```

The digest must be the SHA-256 of the object. `gc` removes objects not referenced by valid manifests. It is destructive for unreferenced objects, so run it only with an explicit store root.

## Memoize a read-only command

```bash
python3 scripts/memo.py --root /path/to/memo --cwd /path/to/project --tool-version tool-1 --read-only -- command --version
```

The key includes the command, resolved working directory, allowlisted environment variables, and tool version. A valid record returns a hit. A miss runs the command and records output only when the return code is zero.

## Compare cached and clean outputs

```bash
python3 scripts/correctness.py --clean /path/to/clean-output --cached /path/to/cached-output
```

The comparison reports missing, extra, and content-changed files. It does not execute the build or decide whether a cache should be trusted.

## Record local timing

`benchmark.py` and `report.py` use local files. Existing benchmark documents define historical methodology; inspect their revision and inputs before comparing values. Missing data is not a performance claim.

## Serve objects locally

```bash
python3 scripts/share.py --root /path/to/store --token PLACEHOLDER --host 127.0.0.1 --port 8766
```

The server accepts only loopback IP addresses, requires `Authorization: Bearer PLACEHOLDER`, validates digest-addressed object bytes, and limits objects to 10 MiB. It is not a LAN or remote deployment contract.
