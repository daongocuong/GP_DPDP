$ErrorActionPreference = 'Stop'

$Workspace = 'D:\LA'
$Repo = Join-Path $Workspace 'opt49'
$Python = Join-Path $Workspace 'environments\gp_dpdp\Scripts\python.exe'
$BuildRoot = Join-Path $Workspace 'opt49_build_reproduction'
$VsDevCmd = 'C:\Program Files\Microsoft Visual Studio\18\Community\Common7\Tools\VsDevCmd.bat'
$FixedM20 = Join-Path $Workspace 'GP-DPDP\GP-DPDP_F4_FixedM20\dvrpsim'
$Source = Join-Path $Repo 'dvrpsim'
$Research = Join-Path $Repo 'research\optimization\i49_native_e1_e2'
$Fixtures = Join-Path $Research 'snapshot_replay\snapshots'

New-Item -ItemType Directory -Path $BuildRoot -Force | Out-Null

function Build-NativeVariant {
    param([string]$Name, [string]$SourcePath, [string[]]$Defines)
    $Target = Join-Path $BuildRoot $Name
    if (Test-Path -LiteralPath $Target) {
        throw "Preserving existing build directory: $Target"
    }
    Copy-Item -LiteralPath $SourcePath -Destination $Target -Recurse
    $MacroLines = @('set F4_PROFILE=', 'set F4_CAPTURE=', 'set F4_EXACT_DISTINCT=')
    foreach ($Define in $Defines) {
        if ($Define -eq 'F4_PROFILE') { $MacroLines[0] = 'set F4_PROFILE=1' }
        if ($Define -eq 'F4_CAPTURE') { $MacroLines[1] = 'set F4_CAPTURE=1' }
        if ($Define -eq 'F4_EXACT_DISTINCT') { $MacroLines[2] = 'set F4_EXACT_DISTINCT=1' }
    }
    $CmdPath = Join-Path $BuildRoot ($Name + '.cmd')
    $Lines = @(
        '@echo off',
        ('call "{0}" -arch=x64 -host_arch=x64 -vcvars_ver=14.44.35207 -winsdk=10.0.22621.0' -f $VsDevCmd),
        'if errorlevel 1 exit /b %errorlevel%',
        'set DISTUTILS_USE_SDK=1',
        'set MSSdk=1'
    ) + $MacroLines + @(
        ('cd /d "{0}"' -f $Target),
        ('"{0}" setup_native.py build_ext --inplace --force' -f $Python),
        'if errorlevel 1 exit /b %errorlevel%',
        ('"{0}" native_manifest.py write' -f $Python),
        'if errorlevel 1 exit /b %errorlevel%'
    )
    [IO.File]::WriteAllLines($CmdPath, $Lines, [Text.Encoding]::ASCII)
    & $CmdPath
    if ($LASTEXITCODE -ne 0) { throw "Build failed for $Name ($LASTEXITCODE)" }
}

Build-NativeVariant -Name 'e0' -SourcePath $FixedM20 -Defines @()
Build-NativeVariant -Name 'e1' -SourcePath $Source -Defines @('F4_PROFILE')
Build-NativeVariant -Name 'e2a' -SourcePath $Source -Defines @('F4_EXACT_DISTINCT')
Build-NativeVariant -Name 'e2ac' -SourcePath $Source -Defines @('F4_EXACT_DISTINCT', 'F4_CAPTURE')

$Parity = Join-Path $Research 'parity_tests\run_parity_matrix.py'
& $Python -B $Parity --fixture-root $Fixtures --native-dir (Join-Path $BuildRoot 'e2ac') `
    --output-csv (Join-Path $Research 'parity_tests\parity_summary.csv') `
    --output-json (Join-Path $Research 'parity_tests\parity_summary.json')
if ($LASTEXITCODE -ne 0) { throw 'Candidate/group parity failed' }

& $Python -B (Join-Path $Research 'benchmark\run_release_matrix.py') `
    --fixture-root $Fixtures --e0-native-dir (Join-Path $BuildRoot 'e0') `
    --e2-native-dir (Join-Path $BuildRoot 'e2a') `
    --measurements-dir (Join-Path $Research 'benchmark\measurements') `
    --summary-csv (Join-Path $Research 'benchmark\benchmark_summary.csv') `
    --summary-json (Join-Path $Research 'benchmark\benchmark_summary.json')
if ($LASTEXITCODE -ne 0) { throw 'Release benchmark failed' }

# Optional isolated 12-process snapshot comparison; this does not run training.
$HeavyFixture = Join-Path $Fixtures 'p41\position_41_group_1357.json.gz'
& $Python -B (Join-Path $Research 'benchmark\run_worker_pool.py') `
    --fixture $HeavyFixture --native-dir (Join-Path $BuildRoot 'e0') `
    --variant E0-12worker --workers 12 `
    --output-dir (Join-Path $Research 'benchmark\worker_pool\e0') `
    --summary (Join-Path $Research 'benchmark\worker_pool\e0_summary.json')
if ($LASTEXITCODE -ne 0) { throw 'E0 worker-pool replay failed' }
& $Python -B (Join-Path $Research 'benchmark\run_worker_pool.py') `
    --fixture $HeavyFixture --native-dir (Join-Path $BuildRoot 'e2a') `
    --variant E2A-12worker --workers 12 `
    --output-dir (Join-Path $Research 'benchmark\worker_pool\e2a') `
    --summary (Join-Path $Research 'benchmark\worker_pool\e2a_summary.json')
if ($LASTEXITCODE -ne 0) { throw 'E2A worker-pool replay failed' }
