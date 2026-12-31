@echo off
setlocal
if /i "%~1"=="capture" (
  set F4_CAPTURE=1
) else if /i "%~1"=="release" (
  set F4_CAPTURE=0
) else (
  echo Usage: build_native_windows.cmd capture^|release
  exit /b 2
)
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvarsall.bat" x64 -vcvars_ver=14.44
if errorlevel 1 exit /b %errorlevel%
set DISTUTILS_USE_SDK=1
set MSSdk=1
set F4_PROFILE=0
set F4_EXACT_DISTINCT=1
set F4_GAP_CHECK=1
set F4_OCCUPANCY=1
set F4_BLOCKING=1
set F4_SEGMENT_REPAIR=0
set F4_INCREMENTAL=0
pushd "%~dp0..\..\..\..\dvrpsim"
"D:\LA\environments\gp_dpdp\Scripts\python.exe" setup_native.py build_ext --inplace --force
set BUILD_RC=%errorlevel%
popd
exit /b %BUILD_RC%
