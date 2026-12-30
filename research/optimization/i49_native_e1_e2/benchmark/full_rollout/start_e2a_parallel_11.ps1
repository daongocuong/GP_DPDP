$ErrorActionPreference = 'Stop'

$Repo = 'D:\LA\opt49'
$Python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$Source = 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim'
$Data = 'D:\LA\datasets\huawei-xingtian\benchmark'
$Research = Join-Path $Repo 'research\optimization\i49_native_e1_e2'
$Trees = Join-Path $Repo 'research\diagnostics\i49_seed42_timeout\trees_g0.json'
$Population = Join-Path $Repo 'research\diagnostics\i49_seed42_timeout\population_g0.csv'
$Output = Join-Path $Research 'benchmark\full_rollout'

Set-Location $Repo

# Start only the first 11 E2-A tasks in priority order while five E0 tasks remain
# active. The later full-matrix E2-A scheduler adopts these active PIDs and fills
# the remaining slots, keeping the total rollout-worker cap at 16.
& $Python -B (Join-Path $Research 'benchmark\run_full_rollout_matrix.py') `
    --variant E2A --build-runtime 'D:\LA\opt49_build\runtime_e2a_final' `
    --source-root $Source --data-root $Data --trees-json $Trees `
    --population-csv $Population --results-root $Output `
    --workers 7 --max-tasks 11 `
    --progress-file (Join-Path $Output 'E2A\progress_priority_11.json')
if ($LASTEXITCODE -ne 0) { throw 'Priority E2-A tranche ended incomplete; inspect progress_priority_11.json and logs.' }
