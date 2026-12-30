$ErrorActionPreference = 'Stop'

$Repo = 'D:\LA\opt49'
$Driver = Join-Path $Repo 'research\optimization\i49_native_e1_e2\benchmark\full_rollout\launch_12worker_cooling_coordinator.ps1'
$Output = Join-Path $Repo 'research\optimization\i49_native_e1_e2\benchmark\full_rollout'
$StatusPath = Join-Path $Output 'background_driver_status.json'
$LogRoot = Join-Path $Output 'background_logs'
$WindowsPowerShell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'

New-Item -ItemType Directory -Force -Path $LogRoot | Out-Null
if (Test-Path -LiteralPath $StatusPath) {
    try { $old = Get-Content -Raw -LiteralPath $StatusPath | ConvertFrom-Json }
    catch { $old = $null }
    if ($old -and $old.driver_pid -and $old.stage -ne 'completed') {
        if (Get-Process -Id $old.driver_pid -ErrorAction SilentlyContinue) {
            throw "Persistent driver already active (PID $($old.driver_pid), stage $($old.stage))."
        }
    }
}

$Stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$Stdout = Join-Path $LogRoot "$Stamp`_driver.stdout.log"
$Stderr = Join-Path $LogRoot "$Stamp`_driver.stderr.log"
$Arguments = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Driver)
$Process = Start-Process -FilePath $WindowsPowerShell -ArgumentList $Arguments `
    -WorkingDirectory $Repo -WindowStyle Hidden -RedirectStandardOutput $Stdout `
    -RedirectStandardError $Stderr -PassThru

[pscustomobject]@{
    started_at = (Get-Date).ToString('o')
    driver_pid = $Process.Id
    stdout = $Stdout
    stderr = $Stderr
    status = $StatusPath
} | ConvertTo-Json -Compress
