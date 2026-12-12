@echo off
cd /d "%~dp0"
env\Scripts\python.exe local_ui.py --open
if errorlevel 1 pause
