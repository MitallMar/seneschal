$ErrorActionPreference='Stop'
$root='C:/Polyana/00/03_Codex/Anna_C1/Forest01'
$f='C:/Polyana/Unreal/Forest59_1212'
$editor=(Resolve-Path "$HOME/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe").Path
$project=(Resolve-Path "$f/Polyana.uproject").Path
if (!(Test-Path "$f/Plugins/ForestAnna/Binaries/Win64/UnrealEditor-ForestAnna.dll")){throw 'Missing ForestAnna'}
New-Item -ItemType Directory $root | Out-Null
$link=[IO.Path]::Combine((Resolve-Path $root).Path,'Anna Forest.lnk')
$shell=New-Object -ComObject WScript.Shell
$s=$shell.CreateShortcut($link)
$s.TargetPath=$editor
$s.WorkingDirectory=(Resolve-Path $f).Path
$s.Arguments='"'+$project+'" /Game/Polyana/Maps/L_TerrainTest -dx12 -NoSplash'
$s.Description='Анна W · Великий Лес · UE 5.9'
$s.Save()
$check=$shell.CreateShortcut($link)
if($check.TargetPath -ne $editor -or $check.Arguments -ne $s.Arguments){throw 'Shortcut failed validation'}
$check.Arguments
