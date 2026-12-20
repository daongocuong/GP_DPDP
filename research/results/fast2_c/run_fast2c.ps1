[CmdletBinding()]
param(
    [string]$Bundle = 'D:\la\reports\benchmarks\new10_windows_release\work\bench',
    [string]$Python = 'D:\la\environments\gp_dpdp\Scripts\python.exe'
)
$ErrorActionPreference = 'Stop'

$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$branch = (& git -c "safe.directory=$repoRoot" -C $repoRoot branch --show-current).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Could not read the current Git branch.' }
if ($branch -ne 'fast2-c') { throw "Run from the fast2-c worktree; current branch is $branch." }
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Python not found: $Python" }
if (-not (Test-Path -LiteralPath (Join-Path $Bundle 'workload_train75.csv') -PathType Leaf)) {
    throw "The pinned benchmark bundle is missing: $Bundle"
}

$runId = Get-Date -Format 'yyyyMMdd_HHmmss_fff'
$resultsRoot = Join-Path $repoRoot 'research\results\fast2_c\runs'
$runRoot = Join-Path $resultsRoot $runId
$stageRoot = Join-Path $runRoot 'stage'
$nativeRoot = Join-Path $runRoot 'native'
$profileNativeRoot = Join-Path $runRoot 'profile_native'
$profileRoot = Join-Path $runRoot 'profile_baseline'
$profileFast2CRoot = Join-Path $runRoot 'profile_fast2c'
$controlRoot = Join-Path $runRoot 'fast2a_control'
$fast2cRoot = Join-Path $runRoot 'fast2c'
New-Item -ItemType Directory -Path $runRoot -Force | Out-Null
$runRoot | Set-Content -LiteralPath (Join-Path $repoRoot 'research\results\fast2_c\last_run.txt') -Encoding utf8

& (Join-Path $repoRoot 'scripts\build_native.ps1') -Python $Python -LogPath (Join-Path $runRoot 'native_build.log')
if ($LASTEXITCODE -ne 0) { throw 'FAST2-A native backend build failed.' }

$stageScript = Join-Path $repoRoot 'research\results\fast2_a\stage_main.py'
& $Python $stageScript $repoRoot (Join-Path $repoRoot 'dvrpsim') $stageRoot
if ($LASTEXITCODE -ne 0) { throw 'Staging the FAST2-A evaluator failed.' }

$buildRScript = Join-Path $repoRoot 'research\results\fast2_c\build_fast2c_native.py'
& $Python $buildRScript $nativeRoot
if ($LASTEXITCODE -ne 0) { throw 'Building the FAST2-C R batch evaluator failed.' }
$rExtension = Get-ChildItem -LiteralPath $nativeRoot -File -Filter 'f4rbatch*.pyd' | Select-Object -First 1
if (-not $rExtension) { throw 'The FAST2-C extension was not produced.' }
Copy-Item -LiteralPath $rExtension.FullName -Destination $stageRoot

$vswhere = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere)) { throw 'vswhere.exe not found.' }
$install = & $vswhere -latest -products '*' -property installationPath
if ($LASTEXITCODE -ne 0 -or -not $install) { throw 'Visual Studio installation was not found.' }
$devcmd = Join-Path $install 'Common7\Tools\VsDevCmd.bat'
$compiler = Join-Path $install 'VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\cl.exe'
if (-not (Test-Path -LiteralPath $devcmd) -or -not (Test-Path -LiteralPath $compiler)) {
    throw 'Expected MSVC toolset 14.44.35207 was not found.'
}
$profileBuildScript = Join-Path $repoRoot 'research\results\fast2_a\build_native_profile.py'
$buildBat = Join-Path $env:TEMP ('gp_dpdp_fast2c_profile_' + [guid]::NewGuid().ToString('N') + '.cmd')
$buildLines = @(
    '@echo off',
    ('call "{0}" -arch=x64 -host_arch=x64 -vcvars_ver=14.44.35207 -winsdk=10.0.22621.0' -f $devcmd),
    'if errorlevel 1 exit /b %errorlevel%',
    'set DISTUTILS_USE_SDK=1',
    'set MSSdk=1',
    ('"{0}" "{1}" "{2}" "{3}"' -f $Python,$profileBuildScript,$Bundle,$profileNativeRoot),
    'if errorlevel 1 exit /b %errorlevel%'
)
[IO.File]::WriteAllLines($buildBat, $buildLines, [Text.Encoding]::ASCII)
try {
    $cmdLine = '/d /c ""{0}""' -f $buildBat
    $buildOutput = & $env:ComSpec $cmdLine 2>&1
    $buildExitCode = $LASTEXITCODE
    $buildOutput | Set-Content -LiteralPath (Join-Path $runRoot 'profile_native_build.log') -Encoding utf8
    if ($buildExitCode -ne 0) { throw 'Building the profiling Graph backend failed.' }
} finally {
    Remove-Item -LiteralPath $buildBat -Force -ErrorAction SilentlyContinue
}

$verifyScript = Join-Path $repoRoot 'research\results\fast2_c\verify_fast2c_batch.py'
& $Python $verifyScript --native-dir $nativeRoot --output (Join-Path $runRoot 'native_preflight.json') `
    --repeats 5 --batch-size 100
if ($LASTEXITCODE -ne 0) { throw 'FAST2-C binary64 R parity/performance preflight failed.' }

$replay = Join-Path $repoRoot 'research\results\fast2_a\replay.py'
$profileCases = @('G1_P87','G0_P3','G0_P97','G0_P7')
& $Python $replay --bundle $Bundle --main-stage $stageRoot --mode main-fast2-a `
    --profile --native-profile $profileNativeRoot --profile-decisions 20 --single-rollout `
    --instances 49 57 --cases $profileCases --no-parity-trace --out $profileRoot
if ($LASTEXITCODE -ne 0) { throw 'FAST2-A phase profile failed.' }

& $Python $replay --bundle $Bundle --main-stage $stageRoot --mode main-fast2c `
    --profile --native-profile $profileNativeRoot --profile-decisions 20 --single-rollout `
    --instances 49 57 --cases $profileCases --no-parity-trace --out $profileFast2CRoot
if ($LASTEXITCODE -ne 0) { throw 'FAST2-C phase profile failed.' }

$profileSummary = Join-Path $runRoot 'profile_summary.json'
& $Python (Join-Path $repoRoot 'research\results\fast2_c\summarize_fast2c_profile.py') `
    $profileRoot $profileSummary --fast2c-profile-dir $profileFast2CRoot
if ($LASTEXITCODE -ne 0) { throw 'FAST2-C profile summary failed.' }

$benchmarkInstances = @('17','41','49','57')
$benchmarkCases = @('G1_P87','G0_P3','G0_P97','G0_P7')
$common = @('--bundle', $Bundle, '--main-stage', $stageRoot, '--single-rollout',
            '--parity-trace', '--instances') + $benchmarkInstances + @('--cases') + $benchmarkCases
& $Python $replay @common --mode main-fast2-a --out $controlRoot
if ($LASTEXITCODE -ne 0) { throw 'FAST2-A control benchmark failed.' }
& $Python $replay @common --mode main-fast2c --out $fast2cRoot
if ($LASTEXITCODE -ne 0) { throw 'FAST2-C benchmark failed.' }

$summaryScript = Join-Path $repoRoot 'research\results\fast2_c\summarize_fast2c.py'
$summaryPath = Join-Path $runRoot 'summary.json'
& $Python $summaryScript $controlRoot $fast2cRoot $profileSummary $summaryPath
if ($LASTEXITCODE -ne 0) { throw "FAST2-C parity mismatch. Inspect $summaryPath and stop integration." }

Write-Host "FAST2-C phase profile, benchmark, and parity summary: $runRoot"
Write-Host 'Fixed worker pool: 16. Per-case timeout: 600 seconds.'
Write-Host 'No GP training was run. FAST2-B and main were not modified or merged.'
