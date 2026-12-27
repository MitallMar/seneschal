param([Parameter(Mandatory)][string]$Work,[string]$Key='K03',[switch]$Verify)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$repo=(Resolve-Path "$PSScriptRoot/../../..").Path
$lib="$repo/polyana/ustye/library/library.py"
$snap="$repo/polyana/codex-skills/packages/character-experiment/scripts/snapshot.py"
$art='C:/Polyana/Dolya/art'
$bl='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
if(!(Test-Path "$Work/source")){
    if ($Verify) {throw 'No snapshot'}
    New-Item -ItemType Directory "$Work/source","$Work/logs","$Work/godot"|Out-Null
    $runtime='C:/Polyana/Dolya/qa/Workshop01/runtime'
    Copy-Item "$runtime/Godot_v4.8-stable_win64*.exe","$runtime/_sc_" "$Work/godot/"
    & "$Work/godot/Godot_v4.8-stable_win64_console.exe" --audio-driver Dummy --version
}
$refs=[ordered]@{F01='DI-0028@F01_v02_ink';K03='DI-0006@drawing01'}
if ($Key -eq 'K04') {$refs.Add('K04','DI-0007@drawing01')}
foreach($id in $refs.Keys){
    $ref=$refs[$id]
    $file="$Work/logs/$id.snapshot.json"
    $dest="$Work/source/$id"
    python -I -B -X utf8 $lib verify $ref
    if($Verify -or (Test-Path -LiteralPath $dest)){
        python -I -B -X utf8 $snap verify $art $file
        python -I -B -X utf8 $snap copy $dest $file
        continue
    }
    $idBase,$rev=$ref.Split('@')
    $card=Get-Content -Raw -Encoding utf8 "$repo/polyana/ustye/library/catalog/$idBase.json" |ConvertFrom-Json
    $slots=if ($id -eq 'F01'){@('master','glb','feet')}else{@('art')}
    $files=($card.versions|Where-Object rev -eq $rev).files |Where-Object slot -In $slots
    $paths=@($files.path)
    python -I -B -X utf8 $snap record $art $file @paths
    $argsTake=@($slots |ForEach-Object {'--slot';$_})
    python -I -B -X utf8 $lib take $ref $dest @argsTake |Out-File -Encoding utf8 "$Work/logs/$id.take.txt"
    python -I -B -X utf8 $snap copy $dest $file
    if($id -eq 'F01'){
        $master="$dest/$(($files|Where-Object slot -eq master).path)"
        & $bl -b --factory-startup --disable-autoexec $master --python-exit-code 1 --python C:/Polyana/Tools/Seneschal/blend_paths.py |Tee-Object "$Work/logs/$id.blend.log"
    }
}
