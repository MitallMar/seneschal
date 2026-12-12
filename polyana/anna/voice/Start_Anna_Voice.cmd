@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONNOUSERSITE=1
set HF_HUB_OFFLINE=1
set HF_HOME=%CD%\cache\hf
set TORCH_HOME=%CD%\cache\torch
env\Scripts\python.exe tools\launch.py
if errorlevel 1 pause
