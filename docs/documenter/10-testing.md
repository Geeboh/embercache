# Testing

The repository uses Python's standard `unittest` discovery. Test source establishes intended assertions and coverage, not a passing result for this documentation run.

## Run the suite

```bash
python3 -m unittest discover -s tests -v
```

The repository instructions also list a compact form:

```bash
python3 -m unittest discover -s tests -q
```

The tests cover installer behavior, cache detection, configuration, correctness comparison, dashboard data, fingerprints, graph closure, memoization, OMP discovery, policy selection, reporting, sharing, storage, build generation, documenter generation, and release preparation.

## Build and artifact checks

```bash
python3 tools/build_installer.py
python3 dist/install_embercache.py --help
```

The build command is source-derived. It regenerates the ignored standalone artifact. The help command checks the generated CLI surface without installing the artifact.

## Evidence rules

- A test definition documents an intended assertion.
- An observed test result must include the exact command, revision, working directory, environment, exit code, and summary.
- Existing release-status pages contain historical operator claims and are not relabeled as observations from this run.
- Benchmark numbers require their recorded inputs and methodology; they are not reproduced here.

## Not covered by the default suite

The source does not establish a complete OS matrix, hosted CI result, production deployment, LAN qualification, or real-world cache savings. Those require separate authorized evidence.
