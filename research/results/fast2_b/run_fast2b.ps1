[CmdletBinding()]
param(
    [string]$Bundle = 'D:\la\reports\benchmarks\new10_windows_release\work\bench',
    [string]$Python = 'D:\la\environments\gp_dpdp\Scripts\python.exe'
)
$ErrorActionPreference = 'Stop'

$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$branch = (& git -c "safe.directory=$repoRoot" -C $repoRoot branch --show-current).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not read the current Git branch.' }
if ($branch -ne 'fast2-b') { throw "Run from the fast2-b branch worktree; current branch is $branch." }
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Python not found: $Python" }
if (-not (Test-Path -LiteralPath (Join-Path $Bundle 'workload_train75.csv') -PathType Leaf)) {
    throw "The pinned benchmark bundle is missing: $Bundle"
}

$runId = Get-Date -Format 'yyyyMMdd_HHmmss'
$resultsRoot = Join-Path $repoRoot 'research\results\fast2_b\runs'
$runRoot = Join-Path $resultsRoot $runId
$stageRoot = Join-Path $runRoot 'stage'
$controlRoot = Join-Path $runRoot 'fast2a_control'
$fast2bRoot = Join-Path $runRoot 'fast2b'
New-Item -ItemType Directory -Path $runRoot -Force | Out-Null
$runRoot | Set-Content -LiteralPath (Join-Path $repoRoot 'research\results\fast2_b\last_run.txt') -Encoding utf8

& (Join-Path $repoRoot 'scripts\build_native.ps1') -Python $Python -LogPath (Join-Path $runRoot 'native_build.log')
if (-not $?) { throw 'Native FAST2-B build failed. See native_build.log.' }

$stageScript = Join-Path $repoRoot 'research\results\fast2_a\stage_main.py'
& $Python $stageScript $repoRoot (Join-Path $repoRoot 'dvrpsim') $stageRoot
if ($LASTEXITCODE -ne 0) { throw 'Staging the built evaluator failed.' }

$preflightScript = Join-Path $repoRoot 'research\results\fast2_b\verify_native_program.py'
$preflight = & $Python $preflightScript
if ($LASTEXITCODE -ne 0) { throw 'Native binary64 preflight failed; replay was not started.' }
$preflight | Set-Content -LiteralPath (Join-Path $runRoot 'native_preflight.json') -Encoding utf8

$replay = Join-Path $repoRoot 'research\results\fast2_a\replay.py'
& $Python $replay --bundle $Bundle --main-stage $stageRoot --mode main-fast2-a `
    --single-rollout --parity-trace --out $controlRoot
if ($LASTEXITCODE -ne 0) { throw 'FAST2-A control replay failed.' }

& $Python $replay --bundle $Bundle --main-stage $stageRoot --mode main-fast2-b `
    --single-rollout --parity-trace --out $fast2bRoot
if ($LASTEXITCODE -ne 0) { throw 'FAST2-B replay failed.' }

$summaryScript = Join-Path $repoRoot 'research\results\fast2_b\summarize_fast2b.py'
$summaryPath = Join-Path $runRoot 'summary.json'
& $Python $summaryScript $controlRoot $fast2bRoot $summaryPath
if ($LASTEXITCODE -ne 0) { throw "Semantic parity mismatch. Inspect $summaryPath; do not publish FAST2-B." }
Write-Host "FAST2-B runs and summary: $runRoot"
Write-Host 'No GP training was run. No GitHub push was performed.'
