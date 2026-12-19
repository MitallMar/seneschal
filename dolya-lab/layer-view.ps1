#requires -Version 7.0
param(
    [string]$Destination=(Join-Path $PSScriptRoot 'bin/Layer01'),
    [string]$Pack,
    [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe'
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($Destination)
$project=Join-Path $PSScriptRoot 'LayerView'
if ((Test-Path -LiteralPath $root) -and (Get-ChildItem -LiteralPath $root -Force)) {
    throw 'Choose an empty output directory'
}
$maps=Join-Path $root 'pack'
[IO.Directory]::CreateDirectory($maps) | Out-Null
& "$PSScriptRoot/layers.ps1" -Destination $root
foreach ($s in 1901,7,3262) {
    if ($Pack) {
        foreach ($d in 1..10) {
            Copy-Item -LiteralPath (Join-Path $Pack "$s-$d.lyr") -Destination $maps
        }
    } else {
        & "$root/Strata.exe" --seed $s --out $maps
        if ($LASTEXITCODE) {throw "Generation failed for seed $s"}
    }
    & python -I -B -X utf8 "$PSScriptRoot/Strata/verify.py" $maps $s
    if ($LASTEXITCODE) {throw "Verification failed for seed $s"}
}
& $Godot --audio-driver Dummy --headless --path $project --import
if ($LASTEXITCODE) {throw 'Godot import'}
& $Godot --audio-driver Dummy --headless --path $project --quit-after 5 -- "--data=$root"
if ($LASTEXITCODE) {throw 'Godot headless'}
& $Godot --audio-driver Dummy --headless --path $project --export-release 'Windows Desktop' "$root/Layer01.exe"
if ($LASTEXITCODE -or !(Test-Path "$root/Layer01.exe")) {throw 'Godot export'}
$link=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $root 'Ярусы 01.lnk'))
$link.TargetPath=Join-Path $root 'Layer01.exe'
$link.Arguments='--audio-driver Dummy'
$link.WorkingDirectory=$root
$link.Save()
Write-Output "$root/Layer01.exe"
