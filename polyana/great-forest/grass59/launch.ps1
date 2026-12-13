$ErrorActionPreference = 'Stop'
$w='C:/Polyana/_work/Grass59_1312'
$t='C:/Polyana/Unreal/Grass59_1312'
$e='C:/Users/Admin/Epic Games/UE_5.9/Engine'
if (Get-Process UnrealEditor -ErrorAction Ignore) {throw 'Другой редактор уже запущен'}
$mem=Get-CimInstance Win32_OperatingSystem
if ($mem.FreePhysicalMemory -lt 9000000 -or $mem.FreeVirtualMemory -lt 12000000) {throw 'Недостаточно свободной памяти'}
$o=New-Item -ItemType Directory -Path "$w/editor$(Get-Date -Format yyyyMMdd_HHmmss)"
$proc=Start-Process -FilePath "$e/Binaries/Win64/UnrealEditor.exe" -ArgumentList "$t/GrassLab.uproject -dx12 -NoSound -NoSplash -unattended -NoTextureStreaming -abslog=$($o.FullName)/ue.log" -WorkingDirectory $t -PassThru
$proc.Id | Set-Content -Encoding ascii "$w/pid"
$o.FullName | Set-Content -Encoding ascii "$w/run"
$proc.Id
