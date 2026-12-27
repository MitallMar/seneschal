param([string]$Root='C:/Polyana/Dolya/art/Carriers01')
$ErrorActionPreference='Stop'
$exe=(Resolve-Path "$Root/godot/Godot_v4.8-stable_win64.exe").Path
$stage=(Resolve-Path "$Root/Show/stage").Path
$lnk=[IO.Path]::Combine((Resolve-Path $Root).Path,'Косоходы.lnk')
if (Test-Path -LiteralPath $lnk){throw 'Use a new delivery'}
$ws=New-Object -ComObject WScript.Shell
$view=$ws.CreateShortcut($lnk)
$view.TargetPath=$exe
$view.Arguments='--audio-driver Dummy --path "'+$stage+'"'
$view.WorkingDirectory=$stage
$view.Description='Колун и Створник · Доля искателя · стенд без звука'
$view.Save()
$again=$ws.CreateShortcut($lnk)
if ($again.TargetPath -ne $exe -or $again.Arguments -ne $view.Arguments) {throw 'Check .lnk'}
"LINK $($again.Arguments)"
