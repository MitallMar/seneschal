param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$vc=Get-ChildItem 'C:/Program Files/Microsoft Visual Studio/*/*/VC/Auxiliary/Build/vcvars64.bat' |
    Sort-Object FullName | Select-Object -Last 1 -ExpandProperty FullName
if (!$vc) {throw 'MSVC x64 required'}
$dest=New-Item -ItemType Directory -Force "$Root/bin"
Push-Location $dest
try {
    & cmd.exe /d /c "call `"$vc`" >nul && cl /nologo /std:c++17 /EHsc /O2 /LD /utf-8 `"$PSScriptRoot/raster.cpp`" /Fe:raster.dll"
    if ($LASTEXITCODE -ne 0) {throw 'MSVC failed'}
} finally {Pop-Location}
