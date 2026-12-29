param(
    [string]$Runtime = (Join-Path $HOME 'Documents/ChatGPT/MAGI'),
    [switch]$Shortcut
)
$ErrorActionPreference = 'Stop'
$app = Join-Path $env:LOCALAPPDATA 'Seneschal/UstyeMonitor'
$work = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$compiler = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$libs = @('Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll','WebView2Loader.dll','LICENSE.txt','NOTICE.txt')
foreach($file in $libs){
    if(!(Test-Path -LiteralPath (Join-Path $Runtime $file) -PathType Leaf)){throw "Missing WebView2 dependency $file"}
}
if(!(Test-Path -LiteralPath (Join-Path $work 'manager01/memory/storage.py'))){throw 'Missing project memory reader'}
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$codex = (Get-Command codex.exe -CommandType Application | Select-Object -First 1).Source
$exe=Join-Path $app 'UstyeMonitor.exe'
if(Get-Process -Name 'UstyeMonitor' -ErrorAction SilentlyContinue){throw 'Exit UstyeMonitor from its tray menu before updating'}
if(!(Test-Path -LiteralPath $app)){New-Item -ItemType Directory -Path $app | Out-Null}
if((Get-Item -LiteralPath $app).LinkType){throw 'Unexpected application directory link'}
$utf=New-Object System.Text.UTF8Encoding($false)
$cfg=@{work=$work;python=$python;codex=$codex} | ConvertTo-Json
[System.IO.File]::WriteAllText((Join-Path $app 'install.json'),$cfg,$utf)
foreach($file in $libs){Copy-Item -LiteralPath (Join-Path $Runtime $file) -Destination (Join-Path $app $file) -Force}
foreach($file in 'monitor.py','resources.py','index.html','app.js','style.css'){
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination (Join-Path $app $file) -Force
}
Add-Type -AssemblyName System.Drawing
$ico=Join-Path $app 'office.ico'
$bmp=New-Object System.Drawing.Bitmap 64,64
$canvas=[System.Drawing.Graphics]::FromImage($bmp)
$canvas.SmoothingMode=[System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$paint=New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(20,104,91))
$canvas.FillEllipse($paint,0,0,64,64)
$pen=New-Object System.Drawing.Pen ([System.Drawing.Color]::White),4
$canvas.DrawLines($pen,[System.Drawing.Point[]]@([System.Drawing.Point]::new(14,18),[System.Drawing.Point]::new(14,39),[System.Drawing.Point]::new(32,50),[System.Drawing.Point]::new(50,39),[System.Drawing.Point]::new(50,18)))
$canvas.DrawLine($pen,32,12,32,43)
$canvas.DrawLine($pen,23,23,23,36)
$canvas.DrawLine($pen,41,23,41,36)
$icon=[System.Drawing.Icon]::FromHandle($bmp.GetHicon())
$stream=[System.IO.File]::Create($ico)
try{$icon.Save($stream)}finally{$stream.Dispose();$icon.Dispose();$canvas.Dispose();$pen.Dispose();$paint.Dispose();$bmp.Dispose()}
$core=Join-Path $app $libs[0]
$forms=Join-Path $app $libs[1]
& $compiler /nologo /target:winexe /platform:x64 /codepage:65001 /optimize+ "/win32icon:$ico" "/out:$exe" "/r:$core" "/r:$forms" /r:System.Web.Extensions.dll (Join-Path $PSScriptRoot 'Monitor.cs')
if($LASTEXITCODE){throw 'Compilation failed'}
if($Shortcut){
    $name=-join([char[]](1059,1087,1088,1072,1074,1083,1103,1102,1097,1080,1081))
    $target=Join-Path ([Environment]::GetFolderPath('Desktop')) ($name+'.lnk')
    $shell=New-Object -ComObject WScript.Shell
    $link=$shell.CreateShortcut($target)
    if((Test-Path -LiteralPath $target) -and $link.TargetPath -ne $exe){throw 'Desktop shortcut name is in use'}
    $link.TargetPath=$exe
    $link.WorkingDirectory=$app
    $link.IconLocation="$exe,0"
    $link.Description=$name
    $link.Save()
    if($shell.CreateShortcut($target).TargetPath -ne $exe){throw 'Invalid shortcut'}
    Write-Output $target
}
Write-Output $exe
