# Собирает только изолированный полигон, без запуска редактора.
param([string]$Engine = "$HOME/Epic Games/UE_5.9/Engine")
$ErrorActionPreference = 'Stop'
$lab = Join-Path $PSScriptRoot 'lab'
$project = Join-Path $lab 'SeneschalLab.uproject'
$plugin = Join-Path $lab 'Plugins/PCGExtendedToolkit'
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    throw 'Сборка полигона отложена. Открыт Unreal Editor.'
}
$os = Get-CimInstance Win32_OperatingSystem
if ($os.FreePhysicalMemory -lt 8MB -or $os.FreeVirtualMemory -lt 16MB) {
    throw 'Мало памяти для пробной сборки. Ориентир — свободно 8 ГиБ ОЗУ и 16 ГиБ виртуальной памяти.'
}
if (!(Test-Path -LiteralPath $project) -or !(Test-Path -LiteralPath "$plugin/PCGExtendedToolkit.uplugin")) {
    throw 'Нет проекта или исходников PCGEx в lab.'
}
$revision = git -C $plugin rev-parse HEAD
if ($revision -ne '37cf9322be14b37e1137aaf9bc35f01438e1c749') {throw 'Другая ревизия PCGEx'}
$log = Join-Path $lab ("compile-{0}.log" -f (Get-Date -Format 'yyyyMMdd-HHmmss'))
& "$Engine/Build/BatchFiles/Build.bat" UnrealEditor Win64 Development "-Project=$project" -DisableAdaptiveUnity -MaxParallelActions=6 -NoHotReloadFromIDE -NoEngineChanges *> $log
if ($LASTEXITCODE -ne 0 -or !(Test-Path "$plugin/Binaries/Win64/UnrealEditor-PCGExtendedToolkit.dll")) {
    throw "Сборка не подтверждена. См. $log"
}
Write-Output "Сборка завершена. Загрузка плагина проверяется отдельно. $log"
