# Rebuild the articulated party from local Two Notches sources on a clean cache.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Project,
    [string]$Study = (Join-Path $PSScriptRoot '../../dolya-art/models02'),
    [string]$Cache = 'C:/Polyana/_work/Ustye/Action01/actors/stock',
    [string]$Blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe',
    [switch]$Rebuild
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath "$Project/project.godot")) {throw "Missing game copy at $Project"}
$baker = Join-Path $PSScriptRoot '../game/actors/source/bake.py'
$version = (Get-FileHash -LiteralPath $baker).Hash
$items = @('radan','ruta','olesh','tala','veya','sava','hound','brute','listener')
$missing = $items | Where-Object { -not (Test-Path -LiteralPath "$Cache/$_.glb") }
if ($Rebuild -or $missing -or !(Test-Path -LiteralPath "$Cache/build.txt") -or $version -ne (Get-Content -LiteralPath "$Cache/build.txt")) {
    New-Item -ItemType Directory -Force -Path $Cache | Out-Null
    & $Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python $baker -- $Cache $Study quick
    if ($LASTEXITCODE -ne 0) {throw 'Articulation failed'}
    Set-Content -LiteralPath "$Cache/build.txt" -Value $version
}
$target = Join-Path $Project 'actors'
New-Item -ItemType Directory -Force -Path $target | Out-Null
foreach ($model in $items) {
    Copy-Item -LiteralPath "$Cache/$model.glb" -Destination $target
}
