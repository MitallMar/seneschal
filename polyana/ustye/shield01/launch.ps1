param([string]$Root='C:/Polyana/Dolya/art/Shield01')
$ErrorActionPreference='Stop'
$Root=(Resolve-Path -LiteralPath $Root).Path
$stage=(Resolve-Path -LiteralPath "$Root/room").Path
$game=(Resolve-Path -LiteralPath 'C:/Polyana/Dolya/qa/Workshop01/runtime/Godot_v4.8-stable_win64.exe').Path
$py=python -I -B -c "from pathlib import Path;import sys; print(Path(sys.executable).with_name('pythonw.exe').resolve(strict=True))"
$shell=New-Object -ComObject WScript.Shell
function New-ShieldShortcut([string]$Title,[string]$Application,[string]$Options,[string]$Directory) {
    $file=Join-Path $Root ($Title+'.lnk')
    if(Test-Path -LiteralPath $file){throw "Existing shortcut $Title"}
    if(-not (Test-Path -LiteralPath $Application -PathType Leaf)){throw $Application}
    $link=$shell.CreateShortcut($file)
    $link.TargetPath=$Application
    $link.Arguments=$Options
    $link.WorkingDirectory=$Directory
    $link.Description="Доля искателя · $Title"
    $link.Save()
    $saved=$shell.CreateShortcut($file)
    if($saved.Arguments -ne $Options -or $saved.TargetPath -ne $Application -or $saved.WorkingDirectory -ne $Directory){throw "Shortcut failed $Title"}
    Write-Output "OK $Title"
}
New-ShieldShortcut 'Щиты в Godot' $game ('--audio-driver Dummy --windowed --resolution 1440x900 --path "'+$stage+'" --script res://shield.gd') $stage
$panel=(Resolve-Path -LiteralPath "$Root/source/panel.pyw").Path
New-ShieldShortcut 'Конструктор щитов' $py ('-B -X utf8 "'+$panel+'"') $Root
