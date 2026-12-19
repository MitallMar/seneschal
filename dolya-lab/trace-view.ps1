#requires -Version 7.0
param(
    [string]$Destination=(Join-Path $PSScriptRoot 'bin/Route05'),
    [string]$SurfaceFolder,
    [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe'
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($Destination)
$project=Join-Path $PSScriptRoot 'TraceView'
if (Test-Path -LiteralPath $root) {
    if (Get-ChildItem -LiteralPath $root -Force) { throw 'Choose an empty output directory' }
} else {
    [IO.Directory]::CreateDirectory($root) | Out-Null
}
if ($SurfaceFolder) {
    foreach ($name in '14.d3','14.rooms') {
        Copy-Item -LiteralPath (Join-Path $SurfaceFolder $name) -Destination $root
    }
} else {
    & "$PSScriptRoot/surface.ps1" -Destination $root -Godot $Godot
}
& "$PSScriptRoot/trace.ps1" -Target Generate -Destination $root
& "$root/TraceGenerate.exe" --surface "$root/14.d3" --seed 1847 --pressure 75 --view "$root/site.d3v" --compare --brief
if ($LASTEXITCODE) {throw 'Site generation'}
& "$root/TraceGenerate.exe" --layer --size 0 --seed 1901 --pressure 100 --view "$root/layer.d3v" --compare --brief
if ($LASTEXITCODE) {throw 'Layer generation'}
& python -I -B -X utf8 "$PSScriptRoot/TraceTests/verify_export.py" "$root/site.d3v" "$root/layer.d3v"
if ($LASTEXITCODE) {throw 'Geometry verification'}
& $Godot --audio-driver Dummy --headless --path $project --import
if ($LASTEXITCODE) {throw 'Godot import'}
& $Godot --audio-driver Dummy --headless --path $project --quit-after 5 -- "--data=$root"
if ($LASTEXITCODE) {throw 'Godot headless'}
& $Godot --audio-driver Dummy --headless --path $project --export-release 'Windows Desktop' "$root/Route05.exe"
if ($LASTEXITCODE -or !(Test-Path "$root/Route05.exe")) {throw 'Godot export'}
Write-Output "$root/Route05.exe"
