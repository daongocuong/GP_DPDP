# Reproducibility and data preservation

## Immutable run evidence

A run directory contains its own configuration, source checksums, ledger, checkpoint, protocol, and audit outputs. Never resume a historical run using a different source snapshot or overwrite its database. The launcher refuses to create a new run at an existing path.

## Environment

New Windows runs use CPython 3.13.17 x64, Cython 3.3.2, orjson 3.13.0, psutil 7.2.2, pybind11 3.1.0, setuptools 84.2.1, SimPy 4.1.2, and native modules built with MSVC 19.44.35230, toolset 14.44.35207 and Windows SDK 10.0.22621.0.

## Data and split

The Huawei benchmark is available at `$env:GP_DPDP_WORKSPACE_ROOT/datasets/huawei-xingtian/benchmark` (repository parent by default). The example configuration uses the predeclared Train75 split. Test25 is excluded from implementation tuning. Historical datasets and split manifests remain unchanged.

## Current evidence boundaries

I17 parity and the compact benchmark are tied to the exact revisions and binary hashes recorded in reports/new10_windows_release. The 16-case batch passed 15/16; it is not rerun here. This consolidation did not test the full 64-instance suite, a long training, or all feature sets. See docs/KNOWN_ISSUES.md.
