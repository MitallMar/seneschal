# Закрыть Unreal и Blender, затем выключить компьютер.
$log = 'C:\Polyana\Tools\vyklyuchenie.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); Add-Content -Path $log -Value "$t  $m" -Encoding UTF8 }
Set-Content -Path $log -Value '' -Encoding UTF8
Start-Sleep -Seconds 10

function Close-App($procName, $title, $waitSec) {
  $p = Get-Process -Name $procName -ErrorAction SilentlyContinue
  if (-not $p) { L "$title уже закрыт"; return $true }
  L "закрываю $title"
  foreach ($x in $p) { if ($x.MainWindowHandle -ne 0) { [void]$x.CloseMainWindow() } }
  $end = (Get-Date).AddSeconds($waitSec)
  while ((Get-Date) -lt $end) {
    if (-not (Get-Process -Name $procName -ErrorAction SilentlyContinue)) { L "$title закрылся"; return $true }
    Start-Sleep -Seconds 2
  }
  L "[!] $title не закрылся за $waitSec с - компьютер НЕ выключаю"
  return $false
}

if (-not (Close-App 'UnrealEditor' 'Unreal' 180)) { exit 1 }
if (-not (Close-App 'blender' 'Blender' 60)) { exit 1 }
L 'выключаю компьютер через 30 с'
shutdown.exe /s /t 30 /c "Выключение после работы с Unreal и Blender"
