@echo off
setlocal
cd /d "%~dp0.."
if not exist work mkdir work
if not exist temp mkdir temp
set TEMP=%CD%\temp
set TMP=%TEMP%
if not defined VCVARS64 set "VCVARS64=C:\Program Files\Microsoft Visual Studio\18\Enterprise\VC\Auxiliary\Build\vcvars64.bat"
call "%VCVARS64%" >nul || exit /b 1
cl /nologo /std:c++20 /utf-8 /EHsc /O2 /fp:fast /openmp /D_CRT_SECURE_NO_WARNINGS "%~dp0bake.cpp" /Fe:work\bake.exe /Fo:work\bake.obj
exit /b %errorlevel%
