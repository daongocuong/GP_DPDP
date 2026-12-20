[CmdletBinding()]
param(
    [string]$Bundle = 'D:\la\reports\benchmarks\new10_windows_release\work\bench',
    [string]$Python = 'D:\la\environments\gp_dpdp\Scripts\python.exe',
    [string]$BaselineStage = 'D:\la\fast2-c-work\research\results\fast2_c\runs\20261220_163342_740\stage'
)
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$run = Join-Path $PSScriptRoot ('runs\' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
$stage = Join-Path $run 'stage'
$native = Join-Path $run 'native_r'
New-Item -ItemType Directory -Path $run | Out-Null
Write-Host "FAST2-D artifacts: $run"

function Invoke-Python {
    & $Python @args
    if ($LASTEXITCODE -ne 0) { throw "Python exited with code $LASTEXITCODE" }
}

& (Join-Path $repo 'scripts\build_native.ps1') -Python $Python -LogPath (Join-Path $run 'native_build.log')
Invoke-Python (Join-Path $repo 'research\results\fast2_a\stage_main.py') $repo (Join-Path $repo 'dvrpsim') $stage
Invoke-Python (Join-Path $repo 'research\results\fast2_c\build_fast2c_native.py') $native
$extension = Get-ChildItem -LiteralPath $native -Filter 'f4rbatch*.pyd' -File | Select-Object -First 1
Copy-Item -LiteralPath $extension.FullName -Destination $stage

$replay = Join-Path $repo 'research\results\fast2_a\replay.py'
$compare = Join-Path $repo 'research\results\fast2_c\summarize_fast2c.py'
$metadata = Join-Path $run 'experiment.json'
'{"experiment":"FAST2-D","workers":16,"timeout_s":600}' | Set-Content -LiteralPath $metadata -Encoding ascii
$flags = @('GP2T_FAST2D_ENCODING', 'GP2T_FAST2D_FEASIBILITY', 'GP2T_FAST2D_S')
$saved = @{}
foreach ($flag in $flags) { $saved[$flag] = [Environment]::GetEnvironmentVariable($flag, 'Process') }

function Invoke-Lane($name, $mode, $activeFlags, $selection, $laneStage) {
    foreach ($flag in $flags) {
        $value = if ($activeFlags -contains $flag) { '1' } else { $null }
        [Environment]::SetEnvironmentVariable($flag, $value, 'Process')
    }
    $directory = Join-Path $run $name
    Invoke-Python $replay --bundle $Bundle --main-stage $laneStage --mode $mode --out $directory --single-rollout --parity-trace @selection
}

try {
    $all = @('--instances', '17', '41', '49', '57')
    $heavy = @('--instances', '49', '57', '--cases', 'G1_P87')
    Invoke-Lane 'D' 'main-fast2c' $flags $all $stage
    Invoke-Lane 'C' 'main-fast2c' @() $all $BaselineStage
    Invoke-Python $compare (Join-Path $run 'C') (Join-Path $run 'D') $metadata (Join-Path $run 'C_vs_D.json')
    Invoke-Lane 'A' 'main-fast2-a' @() $all $BaselineStage
    Invoke-Python $compare (Join-Path $run 'A') (Join-Path $run 'C') $metadata (Join-Path $run 'A_vs_C.json')
    Invoke-Python $compare (Join-Path $run 'A') (Join-Path $run 'D') $metadata (Join-Path $run 'A_vs_D.json')
    Invoke-Lane 'C_heavy' 'main-fast2c' @() $heavy $stage
    foreach ($flag in $flags) {
        Invoke-Lane $flag 'main-fast2c' @($flag) $heavy $stage
        Invoke-Python $compare (Join-Path $run 'C_heavy') (Join-Path $run $flag) $metadata (Join-Path $run "$flag.json")
    }
} finally {
    foreach ($flag in $flags) { [Environment]::SetEnvironmentVariable($flag, $saved[$flag], 'Process') }
    $evidence = Join-Path $PSScriptRoot ('evidence\' + (Split-Path -Leaf $run))
    New-Item -ItemType Directory -Path $evidence | Out-Null
    Get-ChildItem -LiteralPath $run -Filter '*.json' -File | Copy-Item -Destination $evidence
}
