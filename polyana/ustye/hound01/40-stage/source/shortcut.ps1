# Create and re-open a local study shortcut without touching the desktop.
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$start=(Resolve-Path "$root/godot/Godot_v4.8-stable_win64.exe").Path
$folder=(Resolve-Path "$root/Stand").Path
if (!(Test-Path "$root/godot/_sc_") -or !(Test-Path "$folder/project.godot")){throw 'Wrong project or Godot'}
$path=Join-Path (Split-Path -Parent $root) 'Гончая.lnk'
if(Test-Path $path){throw 'Shortcut already exists'}
$ws=New-Object -ComObject WScript.Shell
$lnk=$ws.CreateShortcut($path)
$lnk.TargetPath=$start
$lnk.WorkingDirectory=$folder
$lnk.Arguments='--audio-driver Dummy --path "'+$folder+'" --windowed'
$lnk.Description='Доля искателя · Гончая M2-1 · Стенд'
$lnk.WindowStyle=1
$lnk.Save()
$check=$ws.CreateShortcut($path)
if($check.TargetPath -ne $start -or $check.WorkingDirectory -ne $folder -or $check.Arguments -ne $lnk.Arguments){throw 'Shortcut mismatch'}
Write-Output ("PASS "+$check.TargetPath+" "+$check.Arguments)
