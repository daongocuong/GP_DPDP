param(
    [string]$RunRoot = 'D:\LA\gp_runs\I49_F4_BLOCKING_seed42_M20'
)
$ErrorActionPreference = 'Stop'
$RepoRoot = 'D:\LA\opt49_f4_blocking'
$Python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$Support = Join-Path $RepoRoot 'research\training\i49_f4_blocking_seed42\prepare_training.py'
$Template = 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\F4_DMC_MIXW_D24_I01_seed42_M20'
$SourceRoot = 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim'
$DataRoot = 'D:\LA\datasets\huawei-xingtian\benchmark'
$RuntimeRoot = Join-Path $RepoRoot 'dvrpsim'
& $Python -B $Support --template $Template --source-root $SourceRoot --data-root $DataRoot --runtime-root $RuntimeRoot --output $RunRoot
if ($LASTEXITCODE -ne 0) { throw "Preparation failed with exit code $LASTEXITCODE" }
