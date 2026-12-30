$ErrorActionPreference = 'Stop'

$Repo = 'D:\LA\opt49'
$Driver = Join-Path $Repo 'research\optimization\i49_native_e1_e2\benchmark\full_rollout\run_12worker_cooling_coordinator.ps1'
$Output = Join-Path $Repo 'research\optimization\i49_native_e1_e2\benchmark\full_rollout'
$LogRoot = Join-Path $Output 'background_logs'
$WindowsPowerShell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'

New-Item -ItemType Directory -Force -Path $LogRoot | Out-Null
$Stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$Stdout = Join-Path $LogRoot "$Stamp`_cooling_driver.stdout.log"
$Stderr = Join-Path $LogRoot "$Stamp`_cooling_driver.stderr.log"
$Arguments = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Driver)
$Process = Start-Process -FilePath $WindowsPowerShell -ArgumentList $Arguments `
    -WorkingDirectory $Repo -WindowStyle Hidden -RedirectStandardOutput $Stdout `
    -RedirectStandardError $Stderr -PassThru

[pscustomobject]@{
    started_at = (Get-Date).ToString('o')
    coordinator_pid = $Process.Id
    stdout = $Stdout
    stderr = $Stderr
} | ConvertTo-Json -Compress
