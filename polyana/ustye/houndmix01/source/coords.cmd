@echo off
setlocal
cd /d "%~1"
set TEMP=%CD%\tmp
set TMP=%TEMP%
if not defined VCVARS64 set "VCVARS64=C:\Program Files\Microsoft Visual Studio\18\Enterprise\VC\Auxiliary\Build\vcvars64.bat"
call "%VCVARS64%" >nul || exit /b 1
cl /nologo /std:c++20 /utf-8 /EHsc /O2 /D_CRT_SECURE_NO_WARNINGS "%~dp0raster.cpp" /Fe:raster.exe /Fo:raster.obj || exit /b 1
for %%n in (0) do raster.exe original\Hound01\30-surface\v05\bake\model.bin %%n atlas%%n.f32 || exit /b 1
