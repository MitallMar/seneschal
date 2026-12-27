param([string]$Destination="C:/Polyana/_work/Ustye/Roll01/tools")
$ErrorActionPreference="Stop"
$vc=Get-ChildItem 'C:/Program Files/Microsoft Visual Studio/*/*/VC/Auxiliary/Build/vcvars64.bat' | Sort-Object FullName -Descending | Select-Object -First 1
if(!$vc){throw "Visual C++ x64 required"}
New-Item -ItemType Directory -Force -Path $Destination | Out-Null
Push-Location $Destination
try {
    $source=Join-Path $PSScriptRoot 'overlap.cpp'
    $cmd='call "'+$vc.FullName+'" >nul && cl /nologo /O2 /std:c++17 /EHsc /LD /utf-8 "'+$source+'" /Fe:overlap.dll'
    & cmd.exe /d /c $cmd
    if ($LASTEXITCODE) {throw "Compiler failed"}
} finally {Pop-Location}
