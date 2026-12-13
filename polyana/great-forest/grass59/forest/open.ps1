$ErrorActionPreference = 'Stop'
$root='C:/Polyana/_work/GrassMain59_1312'
$f='C:/Polyana/Unreal/Forest59_1212'
$exe='C:/Users/Admin/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe'
if (Get-Process UnrealEditor -ErrorAction Ignore) {throw 'Другой редактор уже работает'}
$m=Get-CimInstance Win32_OperatingSystem
if ($m.FreePhysicalMemory -lt 15000000 -or $m.FreeVirtualMemory -lt 32000000) {throw 'Не хватает памяти для леса'}
if (!(Test-Path "$root/original.json")) {throw 'Нет резервной копии'}
$p=Start-Process -FilePath $exe -ArgumentList "$f/Polyana.uproject /Game/Polyana/Maps/L_TerrainTest -dx12" -WorkingDirectory $f -PassThru
$p.Id |Set-Content -Encoding ascii "$root/pid"
$p.Id
