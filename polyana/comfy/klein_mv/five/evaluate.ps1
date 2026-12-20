param([Parameter(Mandatory)][string]$Run,[Parameter(Mandatory)][string]$Godot,[Parameter(Mandatory)][string]$Blender)
$ErrorActionPreference="Stop"
$root=Split-Path $PSScriptRoot
$cp="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/.venv/Scripts/python.exe"
$stage="$Run/stage"
if (!(Test-Path "$stage/project.godot")){
    New-Item -ItemType Directory -Force $stage | Out-Null
    Copy-Item "$root/../pixal_ustye/stage/*" $stage
    $s=Get-Content "$stage/look.gd" -Raw
    $s=$s.Replace('span = 1.38 if key == "jacket" else 1.15','span = 1.20 * maxf(1.0, maxf(box.size.x, box.size.z) / box.size.y)')
    Set-Content "$stage/look.gd" $s -Encoding utf8
    & $Godot --headless --path $stage --import *> "$Run/import.log"
    if($LASTEXITCODE){throw 'stage import failed'}
}
$runName=(Get-Item $Run).Name
foreach($obj in (Get-Content "$Run/items.json" -Raw -Encoding utf8|ConvertFrom-Json)){
    if($obj.id -cnotmatch '^[a-z0-9_]{1,36}$'){throw 'invalid id'}
    $key=$runName+'_'+$obj.id
    $dir="$Run/$key"
    if(!(Test-Path "$dir/mesh.json") -or (Test-Path "$dir/qa.json")){continue}
    $timer=[Diagnostics.Stopwatch]::StartNew()
    $file="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Shared/output/Seneschal/$key/mesh/PBR_00001.glb"
    $info=& $cp -I -B -X utf8 "$root/../pixal_orc/mesh_check.py" $file
    if($LASTEXITCODE){throw "$key invalid mesh"}
    $blend=[IO.Path]::ChangeExtension($file,'blend')
    if(!(Test-Path $blend)){
        & $Blender -b -t 4 --factory-startup --python-exit-code 1 --python "$root/inspect_glb.py" -- $file *> "$dir/blender.log"
        if ($LASTEXITCODE){throw "$key Blender"}
    }
    if(!(Select-String '^VERIFIED ' "$dir/blender.log")){throw "$key reopen"}
    New-Item -ItemType Directory -Force "$dir/shots"|Out-Null
    & $Godot --audio-driver Dummy --path $stage --position 4200,2200 --script res://look.gd -- $file "$dir/shots/item" pack 0 *> "$dir/godot.log"
    $log=Get-Content "$dir/godot.log" -Raw
    if($LASTEXITCODE -or $log -notmatch 'DONE pack' -or $log -match 'ERROR:|SCRIPT ERROR' -or @(Get-ChildItem "$dir/shots" -Filter '*.png').Count -ne 10){throw "$key Godot"}
    $stat=$info|ConvertFrom-Json
    $stat|Add-Member -NotePropertyName seconds -NotePropertyValue ([Math]::Round($timer.Elapsed.TotalSeconds,2))
    $stat|Add-Member -NotePropertyName sha256 -NotePropertyValue (Get-FileHash $file).Hash
    $stat|ConvertTo-Json|Set-Content "$dir/qa.json" -Encoding utf8
    "$key verified $($stat.triangles) triangles $($stat.seconds) seconds"
}
