# Embercache reference

Generated from the current source tree by `documenter`. This file describes inventory, not release approval.

## Version

`0.2.0`

## Scripts

- `scripts/benchmark.py`
- `scripts/cachectl.py`
- `scripts/config.py`
- `scripts/correctness.py`
- `scripts/dashboard.py`
- `scripts/fingerprint.py`
- `scripts/memo.py`
- `scripts/omp.py`
- `scripts/policy.py`
- `scripts/report.py`
- `scripts/share.py`
- `scripts/store.py`

## Tests

- `tests/test_benchmark.py`
- `tests/test_build.py`
- `tests/test_cachectl.py`
- `tests/test_config.py`
- `tests/test_correctness.py`
- `tests/test_dashboard.py`
- `tests/test_documenter.py`
- `tests/test_fingerprint.py`
- `tests/test_install.py`
- `tests/test_memo.py`
- `tests/test_omp.py`
- `tests/test_policy.py`
- `tests/test_report.py`
- `tests/test_share.py`
- `tests/test_store.py`

## Dashboard files

- `dashboard/index.html`

## Verification

Run `python3 -m unittest discover -s tests -q` to run the repository test suite. Run `python3 tools/build_installer.py` to rebuild the standalone installer.

The generated reference does not claim hosted CI, cross-platform compatibility, cache savings, or final release readiness.
