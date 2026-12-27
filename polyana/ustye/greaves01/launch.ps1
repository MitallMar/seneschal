# Create a local shortcut next to the offline review. No game settings are changed.
param([Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
$project=(Resolve-Path -LiteralPath (Join-Path $Root 'room')).Path
$engine='C:/Polyana/Dolya/qa/Workshop01/runtime/Godot_v4.8-stable_win64.exe'
if(!(Test-Path -LiteralPath $engine) -or !(Test-Path -LiteralPath (Join-Path $project 'stage.gd'))){throw 'Check portable engine and local project'}
$path=Join-Path (Split-Path -Parent $project) 'Дозорный — примерить.lnk'
if(Test-Path -LiteralPath $path){throw 'Shortcut exists'}
$shell=New-Object -ComObject WScript.Shell
$link=$shell.CreateShortcut($path)
$link.TargetPath=$engine
$link.WorkingDirectory=$project
$link.Arguments='--audio-driver Dummy --windowed --resolution 1280x800 --path "'+$project+'" --script res://stage.gd'
$link.Description='EQ14 · Поножи дозорного. Сапоги, обе ноги, шесть движений.'
$link.Save()
$check=$shell.CreateShortcut($path)
if($check.Arguments -ne $link.Arguments){throw 'Wrong launch arguments'}
Write-Output $check.Arguments
