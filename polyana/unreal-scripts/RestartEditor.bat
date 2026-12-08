@echo off
:wait
timeout /t 2 /nobreak >nul
tasklist /FI "PID eq 18260" | find "18260" >nul && goto wait
timeout /t 3 /nobreak >nul
start "" "C:\Polyana\Unreal\Polyana\Polyana.uproject"
