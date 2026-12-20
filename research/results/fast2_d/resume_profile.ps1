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
$native = Join-Path $run 'profile_native'
$builder = Join-Path $repo 'research\results\fast2_a\build_native_profile.py'
$vswhere = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$install = & $vswhere -latest -products '*' -property installationPath
$devcmd = Join-Path $install 'Common7\Tools\VsDevCmd.bat'
$buildCommand = Join-Path $run 'build_profile.cmd'
@(
    '@echo off'
    ('call "{0}" -arch=x64 -host_arch=x64 -vcvars_ver=14.44.35207 -winsdk=10.0.22621.0' -f $devcmd)
    'if errorlevel 1 exit /b %errorlevel%'
    'set DISTUTILS_USE_SDK=1'
    'set MSSdk=1'
    ('"{0}" "{1}" "{2}" "{3}" --sample-hot' -f $Python,$builder,$Bundle,$native)
    'exit /b %errorlevel%'
) | Set-Content -LiteralPath $buildCommand -Encoding ascii
& $env:ComSpec /d /c $buildCommand
if ($LASTEXITCODE -ne 0) { throw 'Sampled profiling backend build failed.' }
$common = @('--bundle', $Bundle, '--main-stage', $stage, '--mode', 'main-fast2c',
            '--native-profile', $native,
            '--single-rollout', '--no-parity-trace')
$summary = Join-Path $PSScriptRoot 'summarize_profile.py'
foreach ($instance in @(57, 49)) {
    $cases = if ($instance -eq 49) { @('G1_P87', 'G0_P97') } else { @('G0_P7', 'G1_P87', 'G0_P3', 'G0_P97') }
    $out = Join-Path $run "I$instance"
    & $Python $replay @common --instances $instance --cases $cases --out $out
    if ($LASTEXITCODE -ne 0) { throw "Profiling I$instance failed. Inspect $out." }
    $results = Join-Path $PSScriptRoot "extended_profile_I$instance.json"
    & $Python $summary $out $results
    if ($LASTEXITCODE -ne 0) { throw "Summarizing I$instance failed." }
}
