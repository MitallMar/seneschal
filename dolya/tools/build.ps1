# Windows x64, Godot 4.8 with matching Windows export templates.
# A fresh staging folder keeps the editor bridge and verification scripts out of the game.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Godot,
    [Parameter(Mandatory)][string]$Stage,
    [Parameter(Mandatory)][string]$Exe
)
$ErrorActionPreference = 'Stop'
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '..')).FullName
$stageDir = [IO.Path]::GetFullPath($Stage)
$output = [IO.Path]::GetFullPath($Exe)
if (Test-Path -LiteralPath $stageDir) { throw 'Specify a new staging folder.' }
if (Test-Path -LiteralPath $output) { throw 'Choose an unused output filename.' }
if ([IO.Path]::GetExtension($output) -ne '.exe') { throw 'Expected an exe filename.' }
foreach ($model in 'hall','guard','scout','mage') {
    if (-not (Test-Path -LiteralPath "$root/art/$model.glb")) { throw 'Run tools/sculpt.py in Blender before exporting.' }
}
New-Item -ItemType Directory -Path "$stageDir/art" | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $output) | Out-Null
Get-ChildItem -LiteralPath $root -File |
    Where-Object { $_.Extension -in '.gd','.tscn','.uid' -or $_.Name -eq 'export_presets.cfg' } |
    Copy-Item -Destination $stageDir
Get-ChildItem -LiteralPath "$root/art" -File |
    Where-Object { $_.Extension -in '.glb','.gdshader','.json','.svg','.uid','.import' } |
    Copy-Item -Destination "$stageDir/art"
$config = [IO.File]::ReadAllText("$root/project.godot")
$config = [regex]::Replace($config, '(?ms)^\[editor_plugins\].*?(?=^\[|\z)', '')
if ($config -match 'godot_mcp') { throw 'Unexpected editor dependency in clean config.' }
[IO.File]::WriteAllText("$stageDir/project.godot",$config,[Text.UTF8Encoding]::new($false))
& $Godot --headless --path $stageDir --import
if ($LASTEXITCODE -ne 0) { throw 'Import failed.' }
& $Godot --headless --path $stageDir --export-release 'Windows Desktop' $output
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $output)) { throw 'Export failed.' }
Get-FileHash -LiteralPath $output -Algorithm SHA256

