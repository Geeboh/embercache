# Configuration

Embercache has two implemented configuration-related surfaces. `scripts/config.py` resolves layered settings. `scripts/cachectl.py` detects repository manifests and reports toolchain hints. Neither surface silently installs tools or chooses among conflicting package managers.

## Layered settings

`config.resolve(defaults, user, project, cli)` applies layers in this order:

1. `defaults`
2. `user`
3. `project`
4. `cli`

Later values replace earlier values for the same key. Each value records its winning source in `sources`. `schema_version` is normalized to `2`.

`config.migrate` accepts schema version `1` or `2`. A missing `schema_version` defaults to version `1`. A version-1 `cache_dir` becomes `store_root` when `store_root` is absent. Non-integer, unsupported, or out-of-range schema versions raise `ValueError`.

The module exposes a JSON CLI that migrates one file:

```bash
python3 scripts/config.py --config /path/to/config.json
```

## Project detection

`cachectl.detect` inspects only the specified directory. It checks known manifest names, lockfile managers, a validated `packageManager` string when `package.json` is small enough to read, local state directory names, and selected compiler-wrapper environment variables.

`cachectl.doctor` probes tools related to detected manifest families, or every supported family with `--all-tools`. Probes use bounded subprocess calls and disable automatic package-manager or toolchain downloads. A missing tool is reported as missing; the helper does not install a replacement.

```bash
python3 scripts/cachectl.py detect --project /path/to/project
python3 scripts/cachectl.py doctor --project /path/to/project
```

## Adaptive policy

`policy.choose` returns a fixed policy when adaptive mode is disabled, measurements are incomplete, or measured overhead removes the candidate benefit. It returns an adaptive policy only when all required finite nonnegative timings exist and the computed net benefit is positive. The policy does not infer benefit from missing measurements.

## Not configured here

The repository contains no single application configuration file that wires every helper together. Each script accepts its own explicit paths and options. Treat roadmap configuration pages as design context unless they match current source behavior.
