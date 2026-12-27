param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$Root=(Resolve-Path -LiteralPath $Root).Path
$target=Join-Path $Root 'godot/Godot_v4.8-stable_win64.exe'
$project=Join-Path $Root 'Stand'
$file=Join-Path $Root 'Гончая — MoCap02.lnk'
foreach ($item in @($target,"$Root/godot/_sc_","$project/data/v10/run.json","$project/data/v11/run.json","$project/project.godot")) {
    if (!(Test-Path -LiteralPath $item -PathType Leaf)) { throw "Missing $item" }
}
$shell=New-Object -ComObject WScript.Shell
$launcher=$shell.CreateShortcut($file)
if ((Test-Path -LiteralPath $file) -and $launcher.TargetPath -ne $target){throw 'Different target'}
$launcher.TargetPath=$target
$launcher.WorkingDirectory=$project
$launcher.Arguments='--audio-driver Dummy --single-window --path "'+$project+'"'
$launcher.Description='Гончая · Захват по цветным снимкам. Пробел — пуск, 1–3 — фазы, Tab — сравнить версии, I — снимки.'
$launcher.IconLocation=$target+',0'
$launcher.WindowStyle=1
$launcher.Save()
$check=$shell.CreateShortcut($file)
if ($check.TargetPath -ne $target -or $check.WorkingDirectory -ne $project -or $check.Arguments -ne $launcher.Arguments){throw 'Shortcut failed verification'}
Write-Output $file
