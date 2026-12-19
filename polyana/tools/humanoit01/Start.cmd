@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0Humanoit.ps1" -Lab "%CD%" %*
if errorlevel 1 (
  if "%~1"=="" pause
  exit /b 1
)
