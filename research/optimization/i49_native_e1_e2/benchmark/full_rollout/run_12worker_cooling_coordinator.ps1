$ErrorActionPreference = 'Stop'

$Repo = 'D:\LA\opt49'
$Python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$Source = 'D:\LA\GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim'
$Data = 'D:\LA\datasets\huawei-xingtian\benchmark'
$Research = Join-Path $Repo 'research\optimization\i49_native_e1_e2'
$Matrix = Join-Path $Research 'benchmark\run_full_rollout_matrix.py'
$Summarizer = Join-Path $Research 'benchmark\summarize_full_rollouts.py'
$Population = Join-Path $Repo 'research\diagnostics\i49_seed42_timeout\population_g0.csv'
$Output = Join-Path $Research 'benchmark\full_rollout'
$PlanPath = Join-Path $Output 'worker_quota_12_plan.json'
$StatusPath = Join-Path $Output 'background_driver_status.json'
$CoolingLog = Join-Path $Output 'cooldown_events.jsonl'
$LogRoot = Join-Path $Output 'background_logs'

Set-Location $Repo
$Plan = Get-Content -Raw -LiteralPath $PlanPath | ConvertFrom-Json
$E0SchedulerPid = [int]$Plan.e0_scheduler_pid
$E2APriorityPid = [int]$Plan.e2a_priority_scheduler_pid
$OldDriverPid = [int]$Plan.old_driver_pid
$HeldPids = @($Plan.held_processes | ForEach-Object { [int]$_.pid })
$FullSchedulerPid = 0
$HeldResumed = $false
$NextCooling = (Get-Date).AddMinutes(30)

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class ThermalProcessControl {
    [DllImport("kernel32.dll", SetLastError=true)] public static extern IntPtr OpenProcess(uint access, bool inherit, uint processId);
    [DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr processHandle);
    [DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr processHandle);
    [DllImport("kernel32.dll", SetLastError=true)] public static extern bool CloseHandle(IntPtr handle);
}
'@

function Invoke-ProcessAction {
    param([int]$TargetPid, [string]$Action)
    $handle = [ThermalProcessControl]::OpenProcess(0x0800, $false, [uint32]$TargetPid)
    if ($handle -eq [IntPtr]::Zero) { return $false }
    try {
        if ($Action -eq 'suspend') { return ([ThermalProcessControl]::NtSuspendProcess($handle) -eq 0) }
        return ([ThermalProcessControl]::NtResumeProcess($handle) -eq 0)
    }
    finally { [void][ThermalProcessControl]::CloseHandle($handle) }
}

function Save-Status {
    param([string]$Stage, [int]$FullPid = 0, [string]$LastCoolingStart = '', [string]$LastCoolingEnd = '')
    $record = [ordered]@{
        schema = 'gpdp-12worker-cooling-driver-v1'
        updated_at = (Get-Date).ToString('o')
        driver_pid = $PID
        old_driver_pid = $OldDriverPid
        stage = $Stage
        actual_worker_cap = 12
        e0_worker_cap = 5
        e2a_priority_active_worker_cap = 7
        e2a_priority_scheduler_pid = $E2APriorityPid
        e0_scheduler_pid = $E0SchedulerPid
        e2a_full_scheduler_pid = $FullPid
        e2a_held_pids = if ($HeldResumed) { @() } else { $HeldPids }
        cooling_interval_seconds = 1800
        cooling_duration_seconds = 180
        next_cooling_at = $NextCooling.ToString('o')
        last_cooling_start = $LastCoolingStart
        last_cooling_end = $LastCoolingEnd
    }
    $temporary = "$StatusPath.tmp"
    $record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $temporary -Encoding UTF8
    Move-Item -LiteralPath $temporary -Destination $StatusPath -Force
}

function Get-RunningWorkerPids {
    $found = @{}
    foreach ($variant in @('E0', 'E2A')) {
        $resultsPath = Join-Path $Output (Join-Path $variant 'results')
        if (-not (Test-Path -LiteralPath $resultsPath)) { continue }
        Get-ChildItem -LiteralPath $resultsPath -File -Filter '*.json' | ForEach-Object {
            try { $r = Get-Content -Raw -LiteralPath $_.FullName | ConvertFrom-Json }
            catch { $r = $null }
            if ($r -and $r.status -eq 'RUNNING' -and $r.pid) {
                $id = [int]$r.pid
                if ((Get-Process -Id $id -ErrorAction SilentlyContinue) -and ($HeldResumed -or $id -notin $HeldPids)) {
                    $found[[string]$id] = $id
                }
            }
        }
    }
    return @($found.Values)
}

function Invoke-CoolingBreak {
    $schedulerPids = @($E0SchedulerPid, $E2APriorityPid, $FullSchedulerPid) | Where-Object { $_ -gt 0 } | Select-Object -Unique
    $workers = @(Get-RunningWorkerPids)
    $pausedSchedulers = @()
    $pausedWorkers = @()
    foreach ($id in $schedulerPids) { if (Invoke-ProcessAction -TargetPid $id -Action 'suspend') { $pausedSchedulers += [int]$id } }
    foreach ($id in $workers) { if (Invoke-ProcessAction -TargetPid $id -Action 'suspend') { $pausedWorkers += [int]$id } }
    $start = Get-Date
    Save-Status -Stage 'cooldown_break'
    Start-Sleep -Seconds 180
    foreach ($id in $pausedWorkers) { [void](Invoke-ProcessAction -TargetPid $id -Action 'resume') }
    foreach ($id in $pausedSchedulers) { [void](Invoke-ProcessAction -TargetPid $id -Action 'resume') }
    $end = Get-Date
    $event = [ordered]@{
        started_at = $start.ToString('o')
        ended_at = $end.ToString('o')
        planned_seconds = 180
        elapsed_seconds = [math]::Round(($end - $start).TotalSeconds, 1)
        worker_pids_paused = $pausedWorkers
        scheduler_pids_paused = $pausedSchedulers
        worker_count_paused = $pausedWorkers.Count
    }
    Add-Content -LiteralPath $CoolingLog -Value ($event | ConvertTo-Json -Compress) -Encoding UTF8
    $script:NextCooling = (Get-Date).AddMinutes(30)
    Save-Status -Stage 'running' -FullPid $FullSchedulerPid `
        -LastCoolingStart $start.ToString('o') -LastCoolingEnd $end.ToString('o')
}

function Start-FullE2AMatrix {
    $stdout = Join-Path $LogRoot 'E2A_full_worker12.stdout.log'
    $stderr = Join-Path $LogRoot 'E2A_full_worker12.stderr.log'
    $arguments = @(
        '-B', $Matrix,
        '--variant', 'E2A',
        '--build-runtime', 'D:\LA\opt49_build\runtime_e2a_final',
        '--source-root', $Source,
        '--data-root', $Data,
        '--trees-json', (Join-Path $Repo 'research\diagnostics\i49_seed42_timeout\trees_g0.json'),
        '--population-csv', $Population,
        '--results-root', $Output,
        '--workers', '12'
    )
    return Start-Process -FilePath $Python -ArgumentList $arguments `
        -WorkingDirectory 'D:\LA\opt49_build\runtime_e2a_final' -WindowStyle Hidden `
        -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
}

function Log-Line([string]$Message) {
    Add-Content -LiteralPath (Join-Path $Output 'background_driver.log') `
        -Value ("{0} {1}" -f (Get-Date).ToString('o'), $Message) -Encoding UTF8
}

Save-Status -Stage 'initial_cooldown'
Log-Line '12-worker plan active: five E0 workers, seven E2-A workers, four E2-A runs held; starting immediate 3-minute cooldown.'
Invoke-CoolingBreak

while ($true) {
    $e0Progress = Get-Content -Raw -LiteralPath (Join-Path $Output 'E0\progress.json') | ConvertFrom-Json
    if ([int]$e0Progress.running -eq 0 -and [int]$e0Progress.queued -eq 0) { break }
    if ((Get-Date) -ge $NextCooling) { Invoke-CoolingBreak; continue }
    Save-Status -Stage 'waiting_for_e0'
    Start-Sleep -Seconds 10
}

# Release the four parked E2-A rollouts after the E0 concurrency share is free.
$resumeResults = @()
foreach ($id in $HeldPids) {
    $ok = Invoke-ProcessAction -TargetPid $id -Action 'resume'
    $resumeResults += [pscustomobject]@{ pid = $id; resumed = $ok }
}
$HeldResumed = $true
$Plan | Add-Member -NotePropertyName held_resumed_at -NotePropertyValue (Get-Date).ToString('o') -Force
$Plan | Add-Member -NotePropertyName held_resume_results -NotePropertyValue $resumeResults -Force
$Plan | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $PlanPath -Encoding UTF8
Log-Line 'E0 is terminal; released the four parked E2-A processes and starting full E2-A with a 12-worker cap.'

$full = Start-FullE2AMatrix
$FullSchedulerPid = $full.Id
Save-Status -Stage 'e2a_full_worker12_running' -FullPid $FullSchedulerPid
$NextCooling = (Get-Date).AddMinutes(30)
while (-not $full.HasExited) {
    $full.Refresh()
    if ((Get-Date) -ge $NextCooling) { Invoke-CoolingBreak; continue }
    Save-Status -Stage 'e2a_full_worker12_running' -FullPid $FullSchedulerPid
    Start-Sleep -Seconds 10
}
$full.Refresh()
while (Get-Process -Id $E2APriorityPid -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 5 }

Save-Status -Stage 'summarizing' -FullPid $FullSchedulerPid
& $Python -B $Summarizer --results-root $Output --population-csv $Population --output-dir $Output
$summaryExit = $LASTEXITCODE
Save-Status -Stage 'completed' -FullPid $FullSchedulerPid
Log-Line "12-worker experiment ended: E2A_full_exit=$($full.ExitCode), summary_exit=$summaryExit."
if ($full.ExitCode -ne 0 -or $summaryExit -ne 0) { exit 1 }
exit 0
