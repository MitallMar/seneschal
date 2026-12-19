#requires -Version 7.0
param(
    [string]$Destination=(Join-Path $PSScriptRoot 'bin/trace'),
    [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe'
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($Destination)
[IO.Directory]::CreateDirectory($root) | Out-Null
& $Godot --audio-driver Dummy --headless --path "$PSScriptRoot/../dolya-3d" --script "$PSScriptRoot/TraceTools/export_surface.gd" -- "$root/14.d3"
if ($LASTEXITCODE -or (Get-Item "$root/14.d3").Length -ne 524828){ throw 'Godot surface' }
& python -B -X utf8 "$PSScriptRoot/TraceTools/rooms.py" "$root/14.rooms"
if ($LASTEXITCODE -or (Get-Item "$root/14.rooms").Length -ne 40000){ throw 'Footprints' }
