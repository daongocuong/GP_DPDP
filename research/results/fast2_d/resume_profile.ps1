param(
    [string]$Bundle = 'D:\la\reports\benchmarks\new10_windows_release\work\bench',
    [string]$Python = 'D:\la\environments\gp_dpdp\Scripts\python.exe',
    [string]$BaselineRun = 'D:\la\fast2-c-work\research\results\fast2_c\runs\20261220_163342_740'
)
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$run = Join-Path $PSScriptRoot ('runs\profile_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
New-Item -ItemType Directory -Path $run | Out-Null
$stage = Join-Path $run 'stage'
Copy-Item -LiteralPath (Join-Path $BaselineRun 'stage') -Destination $stage -Recurse
foreach ($name in @('round_a_runner.py', 'extra_guard.py')) {
    Copy-Item -LiteralPath (Join-Path $repo "dvrpsim\$name") -Destination $stage -Force
}
$replay = Join-Path $repo 'research\results\fast2_a\replay.py'
$native = Join-Path $BaselineRun 'profile_native'
$common = @('--bundle', $Bundle, '--main-stage', $stage, '--mode', 'main-fast2c',
            '--native-profile', $native, '--profile', '--profile-wall-limit', '1800',
            '--single-rollout', '--no-parity-trace')
$summary = Join-Path $PSScriptRoot 'summarize_profile.py'
foreach ($instance in @(49, 57)) {
    $cases = if ($instance -eq 49) { @('G1_P87', 'G0_P97') } else { @('G1_P87', 'G0_P3', 'G0_P97') }
    $out = Join-Path $run "I$instance"
    & $Python $replay @common --instances $instance --cases $cases --out $out
    if ($LASTEXITCODE -ne 0) { throw "Profiling I$instance failed. Inspect $out." }
    $results = Join-Path $PSScriptRoot "extended_profile_I$instance.json"
    & $Python $summary $out $results
    if ($LASTEXITCODE -ne 0) { throw "Summarizing I$instance failed." }
}
