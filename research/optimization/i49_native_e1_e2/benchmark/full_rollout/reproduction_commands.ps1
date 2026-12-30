$ErrorActionPreference = 'Stop'

# This sequential reproduction uses a 12-worker cap. For the currently active
# concurrent run with scheduled cooldowns, use launch_12worker_cooling_coordinator.ps1.

$Repo = 'D:\LA\opt49'
$Python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$Source = 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim'
$Data = 'D:\LA\datasets\huawei-xingtian\benchmark'
$Research = Join-Path $Repo 'research\optimization\i49_native_e1_e2'
$Trees = Join-Path $Repo 'research\diagnostics\i49_seed42_timeout\trees_g0.json'
$Population = Join-Path $Repo 'research\diagnostics\i49_seed42_timeout\population_g0.csv'
$Output = Join-Path $Research 'benchmark\full_rollout'

Set-Location $Repo

# Resume or run the E0 phase. Each completed rollout is atomically persisted.
& $Python -B (Join-Path $Research 'benchmark\run_full_rollout_matrix.py') `
    --variant E0 --build-runtime 'D:\LA\opt49_build\runtime_e0' `
    --source-root $Source --data-root $Data --trees-json $Trees `
    --population-csv $Population --results-root $Output --workers 12
if ($LASTEXITCODE -ne 0) { throw 'E0 matrix has incomplete or failed rollouts; inspect progress.json and logs.' }

# Resume or run the E2-A phase with the same fixed trees and Train75 prefixes.
& $Python -B (Join-Path $Research 'benchmark\run_full_rollout_matrix.py') `
    --variant E2A --build-runtime 'D:\LA\opt49_build\runtime_e2a_final' `
    --source-root $Source --data-root $Data --trees-json $Trees `
    --population-csv $Population --results-root $Output --workers 12
if ($LASTEXITCODE -ne 0) { throw 'E2-A matrix has incomplete or failed rollouts; inspect progress.json and logs.' }

& $Python -B (Join-Path $Research 'benchmark\summarize_full_rollouts.py') `
    --results-root $Output --population-csv $Population `
    --output-dir (Join-Path $Research 'benchmark\full_rollout')
if ($LASTEXITCODE -ne 0) { throw 'Full rollout summary is incomplete or reports semantic mismatch.' }
