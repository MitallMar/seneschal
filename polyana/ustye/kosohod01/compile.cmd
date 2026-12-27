@echo off
setlocal
cd /d "%~1" || exit /b 1
set TEMP=%CD%
set TMP=%TEMP%
if not defined VCVARS64 set "VCVARS64=C:\Program Files\Microsoft Visual Studio\18\Enterprise\VC\Auxiliary\Build\vcvars64.bat"
call "%VCVARS64%" >nul || exit /b 1
cl /nologo /std:c++20 /utf-8 /EHsc /O2 /LD "%~dp0raster.cpp" /Fe:scan.dll /Fo:scan.obj || exit /b 1
