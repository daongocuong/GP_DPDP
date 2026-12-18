# Genetic Programming for Dynamic Pickup and Delivery Problems (GP-DPDP)

GP-DPDP studies two-tree Genetic Programming (GP) policies for the Dynamic Pickup and Delivery Problem (DPDP). The project evaluates dispatch policies in the dvrpsim simulation environment on Huawei Xingtian benchmark instances and retains VNSME as a research baseline.

This repository is the canonical development source. The current Windows integration consolidates the optimized NEW10 research implementation. Integration is not a claim of full validation or readiness for every instance.

## 1. Research objectives

The research objective is to learn dispatch policies that make decisions as orders arrive over time, while respecting vehicle capacity, pickup and delivery precedence, factory operations, travel, and deadlines. Experiments report objective values and their components with auditable run metadata.

## 2. Dynamic Pickup and Delivery Problem

Orders are released dynamically. Each order may contain one or more pickup and delivery items. Vehicles travel between factories and serve committed route stops in a discrete-event simulation. The simulator controls physical events; the GP policy selects feasible dispatch candidates at decision epochs.

## 3. Two-tree Genetic Programming architecture

Each policy has an S tree and an R tree. The feature set and candidate evaluator provide role-specific inputs; both trees are evaluated for candidates and the established tie-breaking rules select a dispatch decision. Existing module names and serialization paths are retained where checkpoint or multiprocessing compatibility depends on them.

## 4. Huawei benchmark dataset

The canonical benchmark path is `$env:GP_DPDP_WORKSPACE_ROOT/datasets/huawei-xingtian/benchmark` (or `../datasets/huawei-xingtian/benchmark` relative to the repository by default). It is exposed as a Windows junction to the benchmark files tracked in the repository's dvrpsim vendor tree, avoiding a second physical copy. Train75/Test25 partition rules remain defined by the experiment configuration. Test25 is not used for implementation tuning.

## 5. dvrpsim simulation environment

The simulator and experiment code are under dvrpsim/. Simulator clock, event processing, vehicle movement, loading, unloading, and route commitments remain in dvrpsim. The acceleration layer changes implementation cost, not the research model.

## 6. VNSME baseline

VNSME scripts and baseline evidence are preserved in the repository. See the [I9, I17 and I33 held-out results](reports/test25_20261217/README.md) for per-seed F4 scores and matched VNSME baselines.

## 7. Native acceleration architecture

The Windows F4 path can use Cython forecast acceleration and a C++17 insertion/candidate backend. Native trace and audit integrations are implemented in the existing adapter modules. The build uses strict floating-point options (/fp:strict) and does not enable fast-math. The runtime checks the CPython ABI and verifies a source and binary hash manifest; it fails closed when the expected native modules are absent or mismatched.

The native extensions are built locally and are not committed. Keep the build manifest with the local binary pair. Do not copy a .pyd built for another Python ABI.

## 8. Windows installation

Use CPython 3.13.17 x64 and the pinned dependencies in requirements-windows.txt. The setup script creates `environments/gp_dpdp` from `environments/cpython-3.13.17-x64` under the workspace root (the repository parent by default, or `GP_DPDP_WORKSPACE_ROOT` when set).

~~~powershell
.\setup_windows.ps1
.\check_environment.ps1
~~~

The environment setup does not change Windows security policy or replace historical Python 3.14 installations.

## 9. Native build

Build with Visual Studio 2026 Community, MSVC toolset 14.44.35207, compiler 19.44.35230, and Windows SDK 10.0.22621.0:

~~~powershell
.\build_native.ps1
.\check_environment.ps1
~~~

The build script invokes the matching Visual Studio developer environment and uses C++17, /O2, and /fp:strict. A successful Python import alone is not treated as evidence that the native backend was loaded; the manifest verifier checks the exact ABI binary and hashes.

## 10. Training commands

The supported PowerShell entry point pins the native environment, F4 configuration, Train75, simulator seed 0, rollout timeout 600 seconds, and exactly 16 workers:

~~~powershell
.\train.ps1 -Mode preflight-only
.\train.ps1 -Mode train
~~~

Each new run gets a unique directory under `experiments/training` beneath the workspace root. The launcher refuses to overwrite an existing run. The checked-in example configuration is configs/f4_i17_train75_seed42.json; its population and generation settings match that recorded configuration.

## 11. Experiment configuration

Configuration files record dataset, train split, feature set, GP and simulator seeds, population, generations, operators, fleet, objective and timeout. Run identifiers are preserved in the run configuration and report. New experiments should use a new configuration and run identifier rather than reuse a historical run directory.

## 12. Checkpoint and resume

Resume only from a run-local checkpoint and ledger using the same run source snapshot and environment:

~~~powershell
.\train.ps1 -Mode status -RunId GP2T_F4_DMD24_I17_T225_G10_seed42_r01
.\train.ps1 -Mode resume -RunId GP2T_F4_DMD24_I17_T225_G10_seed42_r01
~~~

The resume command does not copy over or modify checkpoint contents. Historical run directories are not migrated automatically.

## 13. Evaluation and reproducibility

Training outputs include a run-local source fingerprint, protocol, configuration, SQLite ledger, checkpoint, and audit artifacts. Do not edit historical metadata to fit new paths or labels. Benchmark outputs are evidence for their exact source revision and runtime only.

## 14. Project structure

- gp_dpdp/: stable project namespace and public metadata facade.
- dvrpsim/: simulator integration, GP evaluation, audit, checkpoint logic, and native source.
- configs/: checked-in experiment configurations.
- scripts/: Windows setup, environment check, native build, and training launchers.
- tests/: focused integration tests.
- docs/: architecture, reproducibility, known issues, and roadmap.
- datasets/: workspace junction to the canonical Huawei benchmark data.
- experiments/: new training, evaluation, benchmark, validation, and archive outputs.
- reports/: validation, benchmark, research, and consolidation reports.

Historical experiment layout is retained when moving it could invalidate a run's own paths or links.

## 15. Current validation status

Evidence available for the consolidated source includes I17 reference parity at 10/10 and the compact Windows benchmark at 15/16. I41 passed 6/6; I49 passed 5/5; I57 passed 4/5, with one 600.819-second timeout. The benchmark was not repeated during this consolidation.

The compact GP lifecycle evidence also recorded an empty genetic_operator_stats.csv. Large-instance evaluation has not been fully validated through the production training coordinator and ledger. The fixed-tail Hold protocol has a documented experimental audit interface. See docs/VALIDATION_STATUS.md and docs/KNOWN_ISSUES.md for scope and limits.

This repository has not been validated across all 64 instances or for full production training.

## 16. Known limitations

- Large-instance timeout remains possible at the fixed 600-second limit.
- Compact GP lifecycle export has a known operator-statistics defect.
- Full production-runner validation for all large-instance cases is deferred.
- Historical CPython 3.14 runs remain tied to their original environment.
- The default launcher runs two-tree F4 on I17. The I9 and I33 launchers also use depth-matched subtree mutation and Ramped Half-and-Half initialization with target depths 2, 3, and 4. Per role, each Full/Grow method receives 17, 17, and 16 trees at those depths. Existing runs created with the previous operators remain available through status; training requires a depth-matched snapshot.

## 17. Future work

Address the listed correctness and reporting issues, validate the large-instance production runner, improve fixed-timeout performance without reducing the candidate set, and expand scientific validation under preserved train/test rules. Keep future implementation work on the canonical source and manage versions through Git branches, commits, tags, and pull requests.
