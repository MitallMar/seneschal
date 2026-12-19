[CmdletBinding()]
param([Parameter(Mandatory)][string]$Project,
      [string]$Art='C:/Polyana/Dolya/art',
      [string]$Packet='C:/Polyana/Dolya/release/Layer02/pack/3262-1.lyr',
      [string]$Portrait='C:/Polyana/_work/Ustye/Action01/art/companions.png',
      [switch]$Assets)
$ErrorActionPreference='Stop'
$src=(Resolve-Path "$PSScriptRoot/../game").Path
$Project=[IO.Path]::GetFullPath($Project)
if ($Project.StartsWith($src,[StringComparison]::OrdinalIgnoreCase)) {throw 'Use a separate folder'}
if ((Test-Path -LiteralPath $Project) -and (Get-ChildItem -LiteralPath $Project -Force) -and
    !(Test-Path -LiteralPath "$Project/.action01")) {throw 'Use an empty output folder'}
New-Item -ItemType Directory -Force -Path "$Project/ui" | Out-Null
'1' | Set-Content -LiteralPath "$Project/.action01" -Encoding ascii
foreach ($file in Get-ChildItem -LiteralPath $src -Recurse -File) {
    if ($file.FullName.StartsWith((Join-Path $src 'actors/source'),[StringComparison]::OrdinalIgnoreCase)) {continue}
    if ($file.Extension -notin '.gd','.gdshader','.gdshaderinc','.tscn','.godot','.cfg') {continue}
    $name=Join-Path $Project ([IO.Path]::GetRelativePath($src,$file.FullName))
    New-Item -ItemType Directory -Force -Path (Split-Path $name) | Out-Null
    Copy-Item -LiteralPath $file.FullName -Destination $name
}
if ($Assets -or !(Test-Path "$Project/level.bin")) {
    python -I -B -X utf8 "$PSScriptRoot/bake.py" $Packet "$Project/level.bin"
    if ($LASTEXITCODE) {throw 'Layer bake failed'}
    Copy-Item -LiteralPath "$Art/Surface01/ustye.png",$Portrait -Destination "$Project/ui"
    foreach ($f in 'lift','smith','inn','hire','home') {
        Copy-Item -LiteralPath "$Art/Surface01/signs/$f.png" -Destination "$Project/ui"
    }
    foreach ($f in 'faces.png','kit.png') {
        Copy-Item -LiteralPath "$Art/Concept01/Этюд/ui/$f" -Destination "$Project/ui"
    }
    foreach ($f in 'gear.webp','paper.webp') {
        Copy-Item -LiteralPath "$Art/Interface01/Материалы/$f" -Destination "$Project/ui"
    }
    & "$PSScriptRoot/terrain.ps1" -Project $Project
    & "$PSScriptRoot/actors.ps1" -Project $Project
    python -I -B -X utf8 "$PSScriptRoot/foley.py" -o "$Project/sounds"
    if ($LASTEXITCODE) {throw "Sound generation failed"}
}
