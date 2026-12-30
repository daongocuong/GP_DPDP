$ErrorActionPreference = 'Stop'

$Repo = 'D:\LA\opt49'
$Python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$Source = 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim'
$Data = 'D:\LA\datasets\huawei-xingtian\benchmark'
$Research = Join-Path $Repo 'research\optimization\i49_native_e1_e2'
$Matrix = Join-Path $Research 'benchmark\run_full_rollout_matrix.py'
$Summarizer = Join-Path $Research 'benchmark\summarize_full_rollouts.py'
$Trees = Join-Path $Repo 'research\diagnostics\i49_seed42_timeout\trees_g0.json'
$Population = Join-Path $Repo 'research\diagnostics\i49_seed42_timeout\population_g0.csv'
$Output = Join-Path $Research 'benchmark\full_rollout'
$LogRoot = Join-Path $Output 'background_logs'
$StatusPath = Join-Path $Output 'background_driver_status.json'
$DriverLog = Join-Path $Output 'background_driver.log'
$Stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$ArchiveRoot = Join-Path $Output (Join-Path 'interrupted_attempts' $Stamp)

Set-Location $Repo
New-Item -ItemType Directory -Force -Path $LogRoot | Out-Null

# Preserve the RUNNING markers and progress snapshots from the Codex-attached
# attempt before the resumable scheduler overwrites them with new PIDs.
foreach ($variant in @('E0', 'E2A')) {
    $progressName = if ($variant -eq 'E0') { 'progress.json' } else { 'progress_priority_11.json' }
    $variantRoot = Join-Path $Output $variant
    $progressPath = Join-Path $variantRoot $progressName
    $archiveVariant = Join-Path $ArchiveRoot $variant
    New-Item -ItemType Directory -Force -Path (Join-Path $archiveVariant 'results') | Out-Null
    if (Test-Path -LiteralPath $progressPath) {
        Copy-Item -LiteralPath $progressPath -Destination (Join-Path $archiveVariant $progressName)
    }
    $resultsPath = Join-Path $variantRoot 'results'
    if (Test-Path -LiteralPath $resultsPath) {
        Get-ChildItem -LiteralPath $resultsPath -File -Filter '*.json' | ForEach-Object {
            try { $record = Get-Content -Raw -LiteralPath $_.FullName | ConvertFrom-Json }
            catch { $record = $null }
            if ($record -and $record.status -eq 'RUNNING') {
                Copy-Item -LiteralPath $_.FullName -Destination (Join-Path (Join-Path $archiveVariant 'results') $_.Name)
            }
        }
    }
}

function Save-DriverStatus {
    param([string]$Stage, [object]$E0Process, [object]$E2APriorityProcess, [object]$E2AFullProcess,
          [int]$E0Exit = -999, [int]$E2APriorityExit = -999, [int]$E2AFullExit = -999,
          [int]$SummaryExit = -999)
    $record = [ordered]@{
        schema = 'gpdp-persistent-concurrent-driver-v1'
        updated_at = (Get-Date).ToString('o')
        driver_pid = $PID
        stage = $Stage
        worker_plan = @{ e0 = 5; e2a_priority = 11; maximum_total = 16; e2a_full_after_e0 = 16 }
        archive_root = $ArchiveRoot
        e0_scheduler_pid = if ($E0Process) { $E0Process.Id } else { $null }
        e0_exit_code = $E0Exit
        e2a_priority_pid = if ($E2APriorityProcess) { $E2APriorityProcess.Id } else { $null }
        e2a_priority_exit_code = $E2APriorityExit
        e2a_full_pid = if ($E2AFullProcess) { $E2AFullProcess.Id } else { $null }
        e2a_full_exit_code = $E2AFullExit
        summary_exit_code = $SummaryExit
    }
    $temporary = "$StatusPath.tmp"
    $record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $temporary -Encoding UTF8
    Move-Item -LiteralPath $temporary -Destination $StatusPath -Force
}

function Start-MatrixScheduler {
    param([string]$Name, [string]$Variant, [string]$Runtime, [int]$Workers,
          [int]$MaxTasks = 0, [string]$ProgressFile = '')
    $arguments = @(
        '-B', $Matrix,
        '--variant', $Variant,
        '--build-runtime', $Runtime,
        '--source-root', $Source,
        '--data-root', $Data,
        '--trees-json', $Trees,
        '--population-csv', $Population,
        '--results-root', $Output,
        '--workers', "$Workers"
    )
    if ($MaxTasks -gt 0) { $arguments += @('--max-tasks', "$MaxTasks") }
    if ($ProgressFile) { $arguments += @('--progress-file', $ProgressFile) }
    $stdout = Join-Path $LogRoot "$Stamp`_$Name.stdout.log"
    $stderr = Join-Path $LogRoot "$Stamp`_$Name.stderr.log"
    return Start-Process -FilePath $Python -ArgumentList $arguments -WorkingDirectory $Runtime `
        -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
}

function Log-DriverLine([string]$Message) {
    Add-Content -LiteralPath $DriverLog -Value ("{0} {1}" -f (Get-Date).ToString('o'), $Message) -Encoding UTF8
}

$e0 = $null
$e2aPriority = $null
$e2aFull = $null
$e0Exit = -999
$e2aPriorityExit = -999
$e2aFullExit = -999
$summaryExit = -999

try {
    $e0 = Start-MatrixScheduler -Name 'E0_resume_5' -Variant 'E0' `
        -Runtime 'D:\LA\opt49_build\runtime_e0' -Workers 5
    $e2aPriority = Start-MatrixScheduler -Name 'E2A_priority_11' -Variant 'E2A' `
        -Runtime 'D:\LA\opt49_build\runtime_e2a_final' -Workers 7 -MaxTasks 11 `
        -ProgressFile (Join-Path $Output 'E2A\progress_priority_11.json')
    Log-DriverLine "Started concurrent phase: E0 pid=$($e0.Id), E2A priority pid=$($e2aPriority.Id), worker caps 5+11."
    Save-DriverStatus -Stage 'E0 and E2A priority tranche running' -E0Process $e0 -E2APriorityProcess $e2aPriority

    while (-not $e0.HasExited) {
        $e0.Refresh(); $e2aPriority.Refresh()
        Save-DriverStatus -Stage 'E0 and E2A priority tranche running' -E0Process $e0 `
            -E2APriorityProcess $e2aPriority
        Start-Sleep -Seconds 10
    }
    $e0.Refresh(); $e0Exit = $e0.ExitCode
    Log-DriverLine "E0 scheduler exited with code $e0Exit; starting full E2A scheduler at cap 16."

    # The full E2A scheduler adopts still-live priority PIDs and fills only free slots.
    $e2aFull = Start-MatrixScheduler -Name 'E2A_full_12' -Variant 'E2A' `
        -Runtime 'D:\LA\opt49_build\runtime_e2a_final' -Workers 12
    Save-DriverStatus -Stage 'Full E2A matrix running' -E0Process $e0 `
        -E2APriorityProcess $e2aPriority -E2AFullProcess $e2aFull -E0Exit $e0Exit
    while (-not $e2aFull.HasExited) {
        $e2aFull.Refresh(); $e2aPriority.Refresh()
        Save-DriverStatus -Stage 'Full E2A matrix running' -E0Process $e0 `
            -E2APriorityProcess $e2aPriority -E2AFullProcess $e2aFull `
            -E0Exit $e0Exit
        Start-Sleep -Seconds 10
    }
    $e2aFull.Refresh(); $e2aFullExit = $e2aFull.ExitCode
    while (-not $e2aPriority.HasExited) {
        $e2aPriority.Refresh()
        Start-Sleep -Seconds 5
    }
    $e2aPriority.Refresh(); $e2aPriorityExit = $e2aPriority.ExitCode

    Log-DriverLine 'Full rollout schedulers ended; running report summarizer.'
    & $Python -B $Summarizer --results-root $Output --population-csv $Population --output-dir $Output
    $summaryExit = $LASTEXITCODE
    Save-DriverStatus -Stage 'completed' -E0Process $e0 -E2APriorityProcess $e2aPriority `
        -E2AFullProcess $e2aFull -E0Exit $e0Exit -E2APriorityExit $e2aPriorityExit `
        -E2AFullExit $e2aFullExit -SummaryExit $summaryExit
    Log-DriverLine "Finished: E0=$e0Exit, E2A_priority=$e2aPriorityExit, E2A_full=$e2aFullExit, summary=$summaryExit."
    if ($e0Exit -ne 0 -or $e2aFullExit -ne 0 -or $summaryExit -ne 0) { exit 1 }
    exit 0
}
catch {
    Log-DriverLine "Driver error: $($_.Exception.Message)"
    Save-DriverStatus -Stage 'driver_error' -E0Process $e0 -E2APriorityProcess $e2aPriority `
        -E2AFullProcess $e2aFull -E0Exit $e0Exit -E2APriorityExit $e2aPriorityExit `
        -E2AFullExit $e2aFullExit -SummaryExit $summaryExit
    throw
}
