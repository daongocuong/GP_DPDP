[CmdletBinding()]
param(
    [switch]$SkipNative,
    [string]$Python
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$workspace = if ($env:GP_DPDP_WORKSPACE_ROOT) { [IO.Path]::GetFullPath($env:GP_DPDP_WORKSPACE_ROOT) } else { Split-Path -Parent $repo }
if (-not $Python) { $Python = Join-Path $workspace 'environments\gp_dpdp\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Canonical Python environment is missing: $Python. Run setup_windows.ps1." }
$raw = & $Python (Join-Path $PSScriptRoot 'check_environment_probe.py')
if ($LASTEXITCODE -ne 0) { throw 'Python dependency probe failed.' }
$envInfo = $raw | ConvertFrom-Json
if ($envInfo.version -ne '3.13.17' -or $envInfo.machine -notin @('AMD64','x86_64') -or $envInfo.implementation -ne 'cpython' -or $envInfo.abi -ne '.cp313-win_amd64.pyd') { throw "Unsupported Python runtime: $raw" }
$expected = @{ Cython='3.3.2'; orjson='3.13.0'; psutil='7.2.2'; pybind11='3.1.0'; setuptools='84.2.1'; simpy='4.1.2' }
foreach ($name in $expected.Keys) { if ($envInfo.packages.$name -ne $expected[$name]) { throw "Dependency $name mismatch: expected $($expected[$name]), found $($envInfo.packages.$name)." } }
$vswhere = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere)) { throw 'vswhere.exe is missing; install the pinned Visual Studio C++ toolchain.' }
$install = & $vswhere -latest -products '*' -property installationPath
if ($LASTEXITCODE -ne 0 -or -not $install) { throw 'Visual Studio installation was not found.' }
$clPath = Join-Path $install 'VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\cl.exe'
if (-not (Test-Path -LiteralPath $clPath)) { throw "Pinned MSVC toolset is missing: $clPath" }
$sdkPath = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Windows Kits\10\Include\10.0.22621.0'
if (-not (Test-Path -LiteralPath $sdkPath -PathType Container)) { throw "Pinned Windows SDK is missing: $sdkPath" }
$oldPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = 'Continue'
    $compilerOutput = & $clPath /Bv 2>&1
} finally { $ErrorActionPreference = $oldPreference }
$compilerText = $compilerOutput | Out-String
if ($compilerText -notmatch '19\.44\.35230') { throw 'MSVC compiler version does not match 19.44.35230.' }
if (-not $SkipNative) {
    & $Python (Join-Path $repo 'dvrpsim\native_manifest.py') verify
    if ($LASTEXITCODE -ne 0) { throw 'Native backend verification failed. Python fallback is not accepted.' }
}
[pscustomobject]@{
    Status='PASS'; Python=$Python; Runtime=$envInfo.version; Architecture=$envInfo.machine
    Toolset='14.44.35207'; Compiler='19.44.35230'; WindowsSDK='10.0.22621.0'
    NativeVerified=(-not $SkipNative)
} | Format-List
