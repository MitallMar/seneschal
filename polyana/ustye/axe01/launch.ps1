param([string]$Art='C:/Polyana/Dolya/art/Axe01',[string]$Work='C:/Polyana/_work/Ustye/Axe01')
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $Art).Path
$lab=(Resolve-Path -LiteralPath "$root/shore").Path
$engine=(Resolve-Path -LiteralPath "$Work/runtime/Godot_v4.8-stable_win64.exe").Path
$exe=python -I -B -X utf8 -c "import sys,pathlib;print(pathlib.Path(sys.executable).with_name('pythonw.exe'))"
$ws=New-Object -ComObject WScript.Shell
function Set-AxeShortcut([string]$Title,[string]$ExePath,[string]$Options) {
    if(!(Test-Path -LiteralPath $ExePath -PathType Leaf)){throw $ExePath}
    $name="$root/$Title.lnk"
    $link=$ws.CreateShortcut($name)
    $link.TargetPath=$ExePath
    $link.Arguments=$Options
    $link.WorkingDirectory=$root
    $link.Description="Доля искателя · $Title"
    $link.Save()
    $check=$ws.CreateShortcut($name)
    if($check.TargetPath -ne $ExePath -or $check.Arguments -ne $Options -or $check.WorkingDirectory -ne $root){throw $Title}
    Write-Output "OK $Title"
}
foreach($file in 'bench.gd','live.gd'){Copy-Item -LiteralPath "$PSScriptRoot/$file" -Destination "$lab/$file"}
Set-AxeShortcut 'Конструктор топоров' $exe ('-I -B -X utf8 "'+$root+'\source\constructor.pyw"')
Set-AxeShortcut 'Топоры в Godot' $engine ('--audio-driver Dummy --path "'+$lab+'" --resolution 1366x768 --script res://live.gd -- "'+$root+'"')
