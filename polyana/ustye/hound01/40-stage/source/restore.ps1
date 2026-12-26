# Recreate a clean project from lightweight sources and the selected local assets.
param([string]$Project="Replay", [string]$Archive, [string]$Assets)
$ErrorActionPreference="Stop"
$PSNativeCommandUseErrorActionPreference=$true
$stage=Split-Path -Parent $PSScriptRoot
$homeFolder=Split-Path -Parent $stage
if(!$Assets){$Assets=$homeFolder}
if(!$Archive){$Archive=Join-Path (Split-Path -Parent $homeFolder) 'ShiftI26/00-stage/Stand01'}
$target=Join-Path $stage $Project
if($Project -notmatch '^[A-Za-z0-9_-]+$' -or (Test-Path $target)){throw 'Choose a new project ID'}
if(!(Test-Path "$stage/godot/_sc_")){throw 'Use a private Godot 4.8'}
foreach($folder in @('logs','tmp')){New-Item -ItemType Directory -Force "$stage/$folder" | Out-Null}
New-Item -ItemType Directory -Force "$homeFolder/50-trials" | Out-Null
foreach($folder in @('QA','ui','Hound')){New-Item -ItemType Directory -Force "$target/$folder" | Out-Null}
$source=Resolve-Path "$stage/Stand"
foreach($sub in @('','QA','ui')){
    foreach($f in Get-ChildItem "$source/$sub" -File){
        if($f.Extension -in '.gd','.gdshader','.tscn','.godot' -and $f.Name -ne 'strata.gdshader'){
            Copy-Item -LiteralPath $f.FullName -Destination "$target/$sub"
        }
    }
}
foreach($entry in (Get-Content "$PSScriptRoot/control.txt" -Encoding utf8)){
    if($entry -match '\.\.|:|^[\\/]'){throw 'Expected relative control path'}
    New-Item -ItemType Directory -Force (Split-Path -Parent "$target/$entry")|Out-Null
    Copy-Item -LiteralPath "$Archive/$entry" -Destination "$target/$entry"
}
$v="$Assets/20-motion/v08"
$e="$Assets/20-motion/v07/Matron"
python -I -B -X utf8 "$PSScriptRoot/stage.py" $target "H=$v/H/Hound.glb" "M=$v/M/Hound.glb" "L=$v/L/Hound.glb" "E=$e/Hound.glb" "motion=$v/H/motion.json" "mature=$e/motion.json" --maps "$Assets/30-surface/v05/maps"
& "$stage/run.ps1" -Mode import -Project $Project -Label "$Project-initial"
python -I -B -X utf8 "$PSScriptRoot/import_settings.py" $target
& "$stage/run.ps1" -Mode import -Project $Project -Label "$Project-configured"
& "$stage/run.ps1" -Mode smoke -Project $Project -Label "$Project-smoke"
& "$stage/run.ps1" -Mode check -Project $Project -Label "$Project-actions" -Test branches -Orders M
& "$stage/run.ps1" -Mode check -Project $Project -Label "$Project-clip" -Test inspect -Orders M
python -I -B -X utf8 "$PSScriptRoot/glb_audit.py" "$target/Hound/M.glb" "$homeFolder/50-trials/$Project-clip/import.json" "$target/Hound/motion.json"
