@echo off
rem Waits for Unreal Editor to exit, rebuilds the AgentTools C++ module and reopens the project.
rem Start this script, then close Unreal Editor.
set LOG=%~dp0rebuild.log
echo [%time%] waiting for Unreal Editor to exit > "%LOG%"
:wait
tasklist /FI "IMAGENAME eq UnrealEditor.exe" 2>NUL | find /I "UnrealEditor.exe" >NUL
if errorlevel 1 goto build
ping -n 3 127.0.0.1 >NUL
goto wait
:build
ping -n 3 127.0.0.1 >NUL
echo [%time%] building >> "%LOG%"
set UE_SDKS_ROOT=%~dp0AutoSDK
call "C:\Users\Admin\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development -Project="C:\Polyana\Unreal\Polyana\Polyana.uproject" -Plugin="C:\Polyana\Unreal\Polyana\Plugins\AgentTools\AgentTools.uplugin" -NoUBTMakefiles -NoHotReload -MaxParallelActions=6 >> "%LOG%" 2>&1
echo [%time%] build exit code %ERRORLEVEL% >> "%LOG%"
set UE_SDKS_ROOT=
start "" "C:\Users\Admin\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "C:\Polyana\Unreal\Polyana\Polyana.uproject"
echo [%time%] editor relaunched >> "%LOG%"
