$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$python = 'D:\LA\environments\gp_dpdp\Scripts\python.exe'
$native = Join-Path $PSScriptRoot 'pinned_e4\native'
$study = Join-Path $PSScriptRoot 'study.py'
$env:F4_E4_TRAINING_ROOT = 'D:\LA\experiments\training'
$env:F4_E4_RESEARCH_ROOT = Join-Path $repo 'research\results'

Push-Location $native
try {
    $build = 'call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" -vcvars_ver=14.44 && set DISTUTILS_USE_SDK=1 && "' + $python + '" setup.py build_ext --inplace'
    & cmd.exe /d /c $build
    if ($LASTEXITCODE -ne 0) { throw "Pinned E4 native build failed with exit code $LASTEXITCODE" }
}
finally {
    Pop-Location
}

& $python -B $study --workers 12 --resume
if ($LASTEXITCODE -ne 0) { throw "E4 generalization run stopped with exit code $LASTEXITCODE" }
