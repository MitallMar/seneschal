param([string]$Art='C:/Polyana/Dolya/art/Rig01',[string]$Work='C:/Polyana/_work/Ustye/Bracer01')
$ErrorActionPreference='Stop'
$ws=New-Object -ComObject WScript.Shell
$path="$Art/Примерить в Godot.lnk"
$shortcut=$ws.CreateShortcut($path)
$shortcut.TargetPath=(Resolve-Path "$Work/runtime/Godot_v4.8-stable_win64.exe").Path
$shortcut.Arguments='--audio-driver Dummy --path "'+$Art+'/stage" --resolution 1280x800 --script res://stage.gd -- "'+$Art+'"'
$shortcut.WorkingDirectory=(Resolve-Path $Art).Path
$shortcut.Save()
if ($ws.CreateShortcut($path).Arguments -ne $shortcut.Arguments){throw 'Shortcut arguments'}
