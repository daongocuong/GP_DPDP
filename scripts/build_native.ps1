[CmdletBinding()]
param(
    [string]$Python,
    [string]$LogPath
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$workspace = if ($env:GP_DPDP_WORKSPACE_ROOT) { [IO.Path]::GetFullPath($env:GP_DPDP_WORKSPACE_ROOT) } else { Split-Path -Parent $repo }
if (-not $Python) { $Python = Join-Path $workspace 'environments\gp_dpdp\Scripts\python.exe' }
if (-not $LogPath) { $LogPath = Join-Path $workspace 'reports\build_native.log' }
$nativeRoot = Join-Path $repo 'dvrpsim'
& (Join-Path $PSScriptRoot 'check_environment.ps1') -SkipNative -Python $Python
$vswhere = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere)) { throw 'vswhere.exe not found; Visual Studio 2026 Community is required.' }
$install = & $vswhere -latest -products '*' -property installationPath
if ($LASTEXITCODE -ne 0 -or -not $install) { throw 'Visual Studio installation was not found.' }
$devcmd = Join-Path $install 'Common7\Tools\VsDevCmd.bat'
if (-not (Test-Path -LiteralPath $devcmd)) { throw "VsDevCmd.bat missing: $devcmd" }
$toolset = Join-Path $install 'VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\cl.exe'
if (-not (Test-Path -LiteralPath $toolset)) { throw "Expected MSVC toolset 14.44.35207 not found: $toolset" }
$buildBat = Join-Path $env:TEMP ('gp_dpdp_build_' + [guid]::NewGuid().ToString('N') + '.cmd')
$lines = @(
    '@echo off',
    ('call "{0}" -arch=x64 -host_arch=x64 -vcvars_ver=14.44.35207 -winsdk=10.0.22621.0' -f $devcmd),
    'if errorlevel 1 exit /b %errorlevel%',
    'set DISTUTILS_USE_SDK=1',
    'set MSSdk=1',
    'echo WindowsSDKVersion=%WindowsSDKVersion%',
    ('cd /d "{0}"' -f $nativeRoot),
    ('"{0}" "{1}" build_ext --inplace --force' -f $Python,(Join-Path $nativeRoot 'setup_native.py')),
    'if errorlevel 1 exit /b %errorlevel%',
    ('"{0}" "{1}" write' -f $Python,(Join-Path $nativeRoot 'native_manifest.py')),
    'if errorlevel 1 exit /b %errorlevel%'
)
[IO.File]::WriteAllLines($buildBat, $lines, [Text.Encoding]::ASCII)
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $LogPath) | Out-Null
try {
    $cmdLine = '/d /c ""{0}""' -f $buildBat
    $oldPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $buildOutput = & $env:ComSpec $cmdLine 2>&1
        $buildExitCode = $LASTEXITCODE
    } finally { $ErrorActionPreference = $oldPreference }
    $buildOutput | Set-Content -LiteralPath $LogPath -Encoding utf8
    if ($buildExitCode -ne 0) { throw "Native build failed with exit code $buildExitCode. See $LogPath." }
} finally { Remove-Item -LiteralPath $buildBat -Force -ErrorAction SilentlyContinue }
& (Join-Path $PSScriptRoot 'check_environment.ps1') -Python $Python
