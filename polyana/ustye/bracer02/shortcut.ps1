param([string]$Art='C:/Polyana/Dolya/art/Bracer02',[string]$Work='C:/Polyana/_work/Ustye/Bracer02',[string]$Prior='C:/Polyana/Dolya/art/Rig01')
$ErrorActionPreference='Stop'
$ws=New-Object -ComObject WScript.Shell
$path="$Art/Гончая — сравнить в Godot.lnk"
$s=$ws.CreateShortcut($path)
$s.TargetPath=(Resolve-Path "$Work/runtime/Godot_v4.8-stable_win64.exe").Path
$s.Arguments='--audio-driver Dummy --path "'+$Art+'/stage" --resolution 1440x820 --script res://room.gd -- "'+$Art+'" "'+$Prior+'"'
$s.WorkingDirectory=(Resolve-Path $Art).Path
$s.Description='Устье · Наруч E18 на орке и человеке'
$s.Save()
if ($ws.CreateShortcut($path).Arguments -ne $s.Arguments){throw 'Shortcut arguments'}
