# Integration regression evidence

Verification performed on native Windows x64, 2026-12-17, using the canonical CPython 3.13.17 environment.

## Results

- `check_environment.ps1`: passed Python ABI, pinned dependency, MSVC/SDK, native manifest, and extension import checks.
- `python -m unittest discover -s tests -p 'test_*.py' -v`: 3 tests passed (package namespace metadata, exact native extension import and candidate smoke, checkpoint roundtrip and SQLite integrity).
- `python -m unittest discover -s dvrpsim -p 'test_finalize_guard.py' -v`: 5 tests passed.
- `python -m compileall -q dvrpsim gp_dpdp scripts tests`: passed.
- `python dvrpsim/run.py --help`: passed.
- `git diff --check`: passed.
- `train.ps1 -Mode preflight-only`: passed with 16 unique Windows spawn workers. The production worker initializer verified and loaded both native modules in each worker. SQLite integrity was `ok`; no simulator rollout was dispatched.

This is wiring and regression evidence for the consolidated source. It does not exercise large-instance evaluations through the production GP coordinator or prove full training readiness. The recorded historical validation limits are in `VALIDATION_STATUS.md` and `KNOWN_ISSUES.md`.
