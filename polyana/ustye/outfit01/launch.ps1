param([Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
$project=(Resolve-Path -LiteralPath (Join-Path $Root 'room')).Path
$engine='C:/Polyana/Dolya/qa/Workshop01/runtime/Godot_v4.8-stable_win64.exe'
if(!(Test-Path -LiteralPath $engine) -or !(Test-Path -LiteralPath (Join-Path $project 'stage.gd'))){throw 'Check the room and portable runtime'}
$path=Join-Path $Root 'Дозорный перевала.lnk'
if(Test-Path -LiteralPath $path){throw 'Existing shortcut'}
$shell=New-Object -ComObject WScript.Shell
$link=$shell.CreateShortcut($path)
$link.TargetPath=$engine
$link.WorkingDirectory=$project
$link.Arguments='--audio-driver Dummy --windowed --resolution 1440x900 --path "'+$project+'" --script res://stage.gd'
$link.Description='Дозорный перевала · примерочная на шести фигурах'
$link.Save()
if ($shell.CreateShortcut($path).Arguments -ne $link.Arguments){throw 'Shortcut failed'}
