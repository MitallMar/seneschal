# Normal per-user Windows Startup shortcut. Does not rebuild the data collector.
$ErrorActionPreference = 'Stop'
$app = Join-Path $env:LOCALAPPDATA 'Seneschal/UstyeMonitor'
$exe = Join-Path $app 'UstyeMonitor.exe'
if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Install UstyeMonitor first.' }
$dir = [Environment]::GetFolderPath('Startup')
if (!$dir -or !(Test-Path -LiteralPath $dir -PathType Container)) { throw 'Missing Startup folder.' }
$shell = New-Object -ComObject WScript.Shell
$name = -join([char[]](1059,1087,1088,1072,1074,1083,1103,1102,1097,1080,1081))
$target = Join-Path $dir ($name+'.lnk')
foreach ($file in Get-ChildItem -LiteralPath $dir -Filter '*.lnk' -Force) {
    $current = $shell.CreateShortcut($file.FullName)
    if ($current.TargetPath -eq $exe -and $file.FullName -ne $target) {
        throw 'Another startup shortcut already points to UstyeMonitor.'
    }
}
$link = $shell.CreateShortcut($target)
if ((Test-Path -LiteralPath $target) -and $link.TargetPath -ne $exe) {
    throw 'The startup shortcut name is already in use.'
}
$link.TargetPath = $exe
$link.WorkingDirectory = $app
$link.Arguments = '--tray'
$link.IconLocation = "$exe,0"
$link.Description = $name
$link.Save()
$check = $shell.CreateShortcut($target)
if ($check.TargetPath -ne $exe -or $check.Arguments -ne '--tray' -or $check.WorkingDirectory -ne $app) {
    throw 'Unexpected Startup shortcut.'
}
Write-Output $target
