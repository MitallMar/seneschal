param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$Root=(Resolve-Path -LiteralPath $Root).Path
$Project=Join-Path $Root 'Stand'
$Engine=Join-Path $Root 'godot/Godot_v4.8-stable_win64.exe'
$Link=Join-Path $Root 'Гончая — MoCap01.lnk'
foreach ($file in @($Engine,"$Root/godot/_sc_","$Project/project.godot","$Project/data/index.json","$Project/data/clean/run.json")) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
}
$shell=New-Object -ComObject WScript.Shell
$launcher=$shell.CreateShortcut($Link)
if ((Test-Path -LiteralPath $Link) -and $launcher.TargetPath -ne $Engine) { throw 'Existing shortcut for a different target' }
$launcher.TargetPath=$Engine
$launcher.WorkingDirectory=$Project
$launcher.Arguments='--audio-driver Dummy --single-window --path "'+$Project+'"'
$launcher.Description='Гончая v10 · Сравнение скелетной анимации в Godot, примеры F2–F9'
$launcher.IconLocation=$Engine+',0'
$launcher.WindowStyle=1
$launcher.Save()
$check=$shell.CreateShortcut($Link)
if ($check.TargetPath -ne $Engine -or $check.WorkingDirectory -ne $Project -or $check.Arguments -ne $launcher.Arguments) {throw 'Shortcut failed verification'}
Write-Output $Link
