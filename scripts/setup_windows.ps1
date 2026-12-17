[CmdletBinding()]
param([switch]$NoInstall)
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$workspace = if ($env:GP_DPDP_WORKSPACE_ROOT) { [IO.Path]::GetFullPath($env:GP_DPDP_WORKSPACE_ROOT) } else { Split-Path -Parent $repo }
$basePython = Join-Path $workspace 'environments\cpython-3.13.17-x64\python.exe'
$envDir = Join-Path $workspace 'environments\gp_dpdp'
$python = Join-Path $envDir 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $basePython -PathType Leaf)) { throw "Pinned CPython runtime is missing: $basePython" }
$baseVersion = & $basePython --version
if ($LASTEXITCODE -ne 0 -or $baseVersion -notmatch '3\.13\.17') { throw "Pinned CPython version mismatch: $baseVersion" }
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    if (Test-Path -LiteralPath $envDir) { throw "Refusing to overwrite incomplete environment: $envDir. Archive it and retry." }
    & $basePython -m venv $envDir
    if ($LASTEXITCODE -ne 0) { throw 'venv creation failed.' }
}
if (-not $NoInstall) {
    & $python -m pip install --disable-pip-version-check -r (Join-Path $repo 'requirements-windows.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    $freeze = & $python -m pip freeze
    if ($LASTEXITCODE -ne 0) { throw 'Could not export environment lock.' }
    $freeze | Set-Content -LiteralPath (Join-Path $workspace 'environments\gp_dpdp.lock.txt') -Encoding utf8
}
& (Join-Path $PSScriptRoot 'check_environment.ps1') -SkipNative -Python $python
Write-Output "Canonical environment ready: $python"
