param([string]$Root='C:/Polyana/Dolya/art/Outpost01',
[string]$Work='C:/Polyana/_work/Ustye/Outpost01',
[string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe',
[string]$Batch='pilot',[int]$Size=1280,[int]$Frames=15,[switch]$Contact)
$ErrorActionPreference='Stop'
$movie="$Work/film"
$scene="$movie/Project"
$out="$movie/$Batch"
New-Item -ItemType Directory -Force $scene|Out-Null
if(Test-Path "$out/f00000000.png"){throw 'Choose a new batch for the next shoot'}
New-Item -ItemType Directory -Force $out|Out-Null
& python "$PSScriptRoot/flight.py" $Root $Work
Copy-Item "$PSScriptRoot/post.gd","$PSScriptRoot/film.gd" -Destination $scene
(Get-Content "$PSScriptRoot/post.tscn" -Raw).Replace('post.gd','film.gd')|Set-Content "$scene/post.tscn"
$h=[int]($Size*9/16)
$s=(Get-Content "$PSScriptRoot/project.godot" -Raw).Replace('1440',"$Size").Replace('864',"$h").Replace('1280',"$Size").Replace('768',"$h")
$s.Replace('msaa_3d=2','msaa_3d=1').Replace('atlas_size=2048','atlas_size=4096')|Set-Content "$scene/project.godot"
& $Godot --headless --audio-driver Dummy --path $scene --import --log-file "$out/import.log" 1> "$out/import.out" 2> "$out/import.err"
if($LASTEXITCODE){throw 'Import'}
$flags=@('--path',$scene,'--audio-driver','Dummy','--resolution',"${Size}x$h",'--disable-vsync','--fixed-fps','60','--write-movie',"$out/f.png",'--quit-after',"$Frames",'--log-file',"$out/engine.log",'--','--scene',$movie,'--assets',$Root)
if($Contact){$flags+='--contact'}
$proc=Start-Process -FilePath $Godot -ArgumentList $flags -WindowStyle Hidden -PassThru -RedirectStandardOutput "$out/engine.out" -RedirectStandardError "$out/engine.err"
"Godot PID $($proc.Id)"
$proc.WaitForExit()
"exit $($proc.ExitCode)"|Set-Content "$out/exit.txt"
Get-Content "$out/engine.err" -First 8
Get-Content "$out/engine.log" -Tail 10
$files=@(Get-ChildItem "$out/*.png")
"frames $($files.Count)"
if($proc.ExitCode -or $files.Count -ne $Frames){throw "Check frame export $out"}
