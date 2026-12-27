$root = (Resolve-Path "$PSScriptRoot\..\..\..\..\..\diag49_private\raw").Path
while (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {
    $_.CommandLine -match 'i49_seed42_timeout[\\/]scripts[\\/]replay.py' -and $_.CommandLine -notmatch ' child '
}) {
    $stamp = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
    $workers = Get-CimInstance Win32_Process -Filter "Name='python.exe'"
    foreach ($worker in $workers) {
        if ($worker.CommandLine -match 'i49_seed42_timeout\\scripts\\replay.py child (\d+)$') {
            $position = $Matches[1]
            if ($worker.WorkingSetSize -gt 16MB) {
                $cpu = ($worker.KernelModeTime + $worker.UserModeTime) / 10000000
                "$stamp,$position,$cpu,$($worker.WorkingSetSize),$($worker.ReadTransferCount),$($worker.WriteTransferCount)" |
                    Add-Content -LiteralPath "$root\resources.csv" -Encoding ascii
            }
        }
    }
    Start-Sleep -Seconds 10
}
