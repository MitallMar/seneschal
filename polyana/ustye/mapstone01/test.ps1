param([string]$Root='C:/Polyana/Dolya/art/MapStone01',
    [string]$Log='C:/Polyana/_work/Ustye/MapStone01/verified',
    [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe')
$ErrorActionPreference='Stop'
$project="$Root/Etude"
$exe="$Root/MapStone01.exe"
$frames="$Root/frames"
if(!(Test-Path "$project/data.json") -or !(Select-String -Quiet -SimpleMatch 'Каменный затон' "$project/project.godot")){throw 'Wrong project'}
if((Test-Path $Log) -or (Test-Path $exe)){throw 'Use a fresh lab and log folder'}
New-Item -ItemType Directory -Path $Log | Out-Null
& "$PSScriptRoot/sync.ps1" -Dst $project
function Invoke-StoneCheck($name,$file,$options,[switch]$Report){
    $path="$Log/$name.log"
    $arguments=@('--audio-driver','Dummy','--log-file',('"{0}"' -f $path))+$options
    $task=Start-Process -FilePath $file -ArgumentList $arguments -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput "$path.out" -RedirectStandardError "$path.err"
    $code=$task.ExitCode
    $code | Set-Content "$path.code"
    if($code -or (Get-Item "$path.err").Length -or !(Test-Path $path) -or (Select-String -Path $path,"$path.out" -Pattern 'ERROR:|WARNING:|^FAIL |^FATAL')){throw "$name $code"}
    if($Report){
        python -I -B -X utf8 "$PSScriptRoot/../audit/action.py" $path --window --exit-code $code --summary 'FINISH failures=0'
        if($LASTEXITCODE){throw "log $name"}
    }
    "OK $name"
}
$head=@('--headless','--path',('"{0}"' -f $project))
Invoke-StoneCheck import $Godot ($head+@('--import'))
Invoke-StoneCheck smoke $Godot ($head+@('--quit-after','5'))
Invoke-StoneCheck export $Godot ($head+@('--export-release','"Windows Desktop"',('"{0}"' -f $exe)))
$hash=(Get-FileHash $exe).Hash
$hash | Set-Content "$Log/exe.sha256"
foreach($task in 'audit','capture','perf'){
    [array]$opts=if($task -eq 'audit'){@('--headless')}else{@('--resolution','1920x1080','--position','12,32')}
    if($task -eq 'perf'){$opts+=@('--disable-vsync','--max-fps','0')}
    $opts+=@('--quit-after','8000','--',('"{0}"' -f $frames),$task)
    Invoke-StoneCheck $task $exe $opts -Report
}
if((Get-FileHash $exe).Hash -ne $hash){throw 'EXE changed'}
$shell=New-Object -ComObject WScript.Shell
$path="$Root/Каменный затон.lnk"
$link=$shell.CreateShortcut($path)
$link.TargetPath=$exe
$link.Arguments='--audio-driver Dummy --max-fps 60'
$link.WorkingDirectory=$Root
$link.Description='Доля искателя · Каменный затон. Tab — схема, F1 — управление'
$link.Save()
$check=$shell.CreateShortcut($path)
if($check.TargetPath -ne (Resolve-Path $exe).Path -or $check.Arguments -ne $link.Arguments){throw 'shortcut'}
"Verified $hash"
