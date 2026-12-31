param([string]$RunRoot = 'D:\LA\gp_runs\I49_F4_BLOCKING_seed42_M20')
$ErrorActionPreference = 'Stop'
$Python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$RunScript = Join-Path $RunRoot 'run.py'
if (!(Test-Path -LiteralPath $RunScript)) { throw "Training snapshot not found: $RunRoot" }
& $Python -B $RunScript --mode status --workers 12 --source-root 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim' --data-root 'D:\LA\datasets\huawei-xingtian\benchmark'
if ($LASTEXITCODE -ne 0) { throw "Status query exited with code $LASTEXITCODE" }
