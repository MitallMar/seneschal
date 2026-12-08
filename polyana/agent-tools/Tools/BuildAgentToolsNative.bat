@echo off
rem Builds the C++ module of the AgentTools plugin. Close Unreal Editor first: a loaded module cannot be replaced.
rem UE_SDKS_ROOT points UnrealBuildTool at a stub .NET Framework SDK folder (this PC has no .NET Framework SDK).
set UE_SDKS_ROOT=%~dp0AutoSDK
call "C:\Users\Admin\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development -Project="C:\Polyana\Unreal\Polyana\Polyana.uproject" -Plugin="C:\Polyana\Unreal\Polyana\Plugins\AgentTools\AgentTools.uplugin" -NoUBTMakefiles -NoHotReload -MaxParallelActions=6
echo.
echo Exit code: %ERRORLEVEL%
pause
