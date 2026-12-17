# Known issues

## PERF-001 - Large-instance timeout

- Description: I57/G1_P87 exceeded the 600-second rollout limit (recorded runtime 600.819 seconds).
- Evidence: `VALIDATION_STATUS.md`; detailed Windows case records remain in the local workspace validation archive.
- Impact: Some large-instance evaluations can fail within the unchanged timeout.
- Priority: High.
- Status: Open; accepted for source integration. No rerun or further optimization was performed during consolidation.
- Reproduction: Run the pinned historical case using the run protocol in the Windows release report; do not increase the timeout.
- Next action: Profile the exact tested source and improve implementation without reducing candidates or changing GP/simulator semantics.

## EXPORT-001 - Genetic operator statistics

- Description: genetic_operator_stats.csv was empty in the compact GP lifecycle evidence.
- Evidence: `VALIDATION_STATUS.md`; compact-run output remains in the local workspace validation archive.
- Impact: Operator statistics are missing from that run's export.
- Priority: Medium.
- Status: Open.
- Reproduction: Inspect the compact lifecycle run's export directory and ledger.
- Next action: Correct export generation and validate it with a bounded lifecycle regression; do not fabricate rows.

## VALIDATION-001 - Production runner validation

- Description: The large-instance batch did not exercise the full production run_eval_batch coordinator and GP ledger path.
- Evidence: `VALIDATION_STATUS.md`; coordinator-path limitation is recorded in the local release report.
- Impact: Large-instance behavior through the final training runner remains incompletely validated.
- Priority: High.
- Status: Deferred by consolidation scope.
- Reproduction: Follow the official PowerShell entry point and the production-runner evaluation protocol.
- Next action: Validate a fixed-tree batch through production accounting with 16 workers, preserving the 600-second timeout.

## ENV-001 - Runtime compatibility

- Description: A historical entry point used CPython 3.14 while the optimized native backend was built for CPython 3.13.
- Evidence: `VALIDATION_STATUS.md` and the local Windows environment report.
- Impact: A CPython 3.14 process cannot load the CPython 3.13 extension.
- Priority: High.
- Status: Canonical new-run wiring now requires CPython 3.13.17 x64; historical CPython 3.14 runs remain untouched. Full production training validation is deferred.
- Reproduction: `check_environment.ps1` reports runtime and ABI.
- Next action: Keep historical environments pinned for resume; use the canonical 3.13.17 environment for new F4 runs.

## INTEGRATION-001 - Feature-set scope

- Description: The optimized native path is validated for the F4 benchmark scope, not for every supported feature set.
- Evidence: Source mapping and release report.
- Impact: Other feature sets may require their compatible legacy execution path and separate validation.
- Priority: Medium.
- Status: Open; training launcher currently accepts only the pinned F4 configuration.
- Reproduction: Select a non-F4 configuration and observe the launcher rejection.
- Next action: Add explicit per-feature backend routing only with regression evidence.
