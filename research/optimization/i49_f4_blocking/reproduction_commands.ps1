param(
    [string]$Python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe',
    [string]$SourceRoot = 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim',
    [string]$DataRoot = 'D:\LA\datasets\huawei-xingtian\benchmark',
    [string]$HistoricalRolloutRoot = 'D:\LA\opt49\research\optimization\i49_native_e1_e2\benchmark\full_rollout'
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..\..')).Path
$Experiment = Join-Path $RepoRoot 'research\optimization\i49_f4_blocking'
$Runtime = Join-Path $RepoRoot 'dvrpsim'
$Benchmark = Join-Path $Experiment 'benchmark\F4_BLOCKING'
$RunScript = Join-Path $Experiment 'scripts\run_rollouts.py'
$CooldownScript = Join-Path $Experiment 'scripts\cooldown_monitor.py'

$launchTime = Get-Date
$schedulerLog = Join-Path $Benchmark 'scheduler_reproduction.log'
$scheduler = Start-Process -FilePath $Python -ArgumentList @(
    '-B', $RunScript, '--workers', '12', '--timeout-seconds', '7200',
    '--build-runtime', $Runtime, '--source-root', $SourceRoot, '--data-root', $DataRoot
) -WorkingDirectory $Runtime -RedirectStandardOutput $schedulerLog `
  -RedirectStandardError (Join-Path $Benchmark 'scheduler_reproduction.stderr.log') `
  -WindowStyle Hidden -PassThru

$monitor = $null
$progressPath = Join-Path $Benchmark 'progress.json'
while (-not $scheduler.HasExited) {
    if ((Test-Path -LiteralPath $progressPath) -and
        (Get-Item -LiteralPath $progressPath).LastWriteTime -ge $launchTime) {
        $progress = Get-Content -LiteralPath $progressPath -Raw | ConvertFrom-Json
        if (($progress.running -gt 0) -or ($progress.queued -gt 0)) {
            $monitor = Start-Process -FilePath $Python -ArgumentList @(
                '-B', $CooldownScript, '--results-root', $Benchmark,
                '--every-seconds', '1800', '--cooldown-seconds', '180', '--poll-seconds', '5'
            ) -WorkingDirectory $Experiment -RedirectStandardOutput `
              (Join-Path $Benchmark 'cooldown_monitor.stdout.log') -RedirectStandardError `
              (Join-Path $Benchmark 'cooldown_monitor.stderr.log') -WindowStyle Hidden -PassThru
            break
        }
    }
    Start-Sleep -Seconds 1
    $scheduler.Refresh()
}

$scheduler.WaitForExit()
if ($monitor) { Wait-Process -Id $monitor.Id -ErrorAction SilentlyContinue }
if ($scheduler.ExitCode -ne 0) { throw "Rollout scheduler exited with code $($scheduler.ExitCode)." }

& $Python -B (Join-Path $Experiment 'scripts\verify_results.py') --experiment-dir $Experiment
if ($LASTEXITCODE -ne 0) { throw 'Saved-result integrity check failed.' }
& $Python -B (Join-Path $Experiment 'scripts\compare_historical_rollouts.py') `
    --experiment-dir $Experiment --historical-root $HistoricalRolloutRoot
if ($LASTEXITCODE -ne 0) { throw 'Historical rollout parity comparison found a mismatch.' }
& $Python -B (Join-Path $Experiment 'scripts\summarize_results.py') --experiment-dir $Experiment
if ($LASTEXITCODE -ne 0) { throw 'Summary generation failed.' }
