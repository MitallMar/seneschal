# Автотест ярлыка "ЖМИ СЮДА": закрыть Unreal и Blender, затем "нажать" ярлык.
# Claude не закрываем здесь - его перезапуск проверяет сам батник.
$log = 'C:\Polyana\Tools\avtotest.log'
function L($m) { $t = (Get-Date).ToString('HH:mm:ss'); Add-Content -Path $log -Value "$t  $m" -Encoding UTF8 }
Set-Content -Path $log -Value '' -Encoding UTF8
L 'старт автотеста, жду 15 с'
Start-Sleep -Seconds 15

function Close-App($procName, $title, $waitSec) {
  $p = Get-Process -Name $procName -ErrorAction SilentlyContinue
  if (-not $p) { L "$title уже закрыт"; return $true }
  L "закрываю $title (как крестиком окна)"
  foreach ($x in $p) { if ($x.MainWindowHandle -ne 0) { [void]$x.CloseMainWindow() } }
  $end = (Get-Date).AddSeconds($waitSec)
  while ((Get-Date) -lt $end) {
    if (-not (Get-Process -Name $procName -ErrorAction SilentlyContinue)) { L "$title закрылся"; return $true }
    Start-Sleep -Seconds 2
  }
  L "[!] $title не закрылся за $waitSec с (возможно, окно с вопросом). Тест остановлен."
  return $false
}

if (-not (Close-App 'UnrealEditor' 'Unreal' 180)) { exit 1 }
if (-not (Close-App 'blender' 'Blender' 60)) { exit 1 }

L 'пауза 20 с, как будто человек подошёл к компьютеру'
Start-Sleep -Seconds 20

$lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'ЖМИ СЮДА.lnk'
L "нажимаю ярлык: $lnk"
Start-Process -FilePath $lnk
L 'ярлык запущен, дальше работает батник'

# Наблюдение: что поднялось за 15 минут
$end = (Get-Date).AddMinutes(15)
$seen = @{}
while ((Get-Date) -lt $end) {
  foreach ($n in 'UnrealEditor','blender','claude') {
    $up = [bool](Get-Process -Name $n -ErrorAction SilentlyContinue)
    if ($seen[$n] -ne $up) { L "$n -> $(if($up){'запущен'}else{'нет процесса'})"; $seen[$n] = $up }
  }
  foreach ($port in 8000, 9876) {
    $k = "port$port"
    $up = [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
    if ($seen[$k] -ne $up) { L "порт $port -> $(if($up){'слушает'}else{'закрыт'})"; $seen[$k] = $up }
  }
  Start-Sleep -Seconds 3
}
L 'наблюдение закончено'
