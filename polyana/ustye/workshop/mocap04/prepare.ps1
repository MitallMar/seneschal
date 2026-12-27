param([string]$Root='C:/Polyana/Dolya/qa/MoCap04',[switch]$Verify)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$repo=(Resolve-Path "$PSScriptRoot/../../../..").Path
$lib="$repo/polyana/ustye/library/library.py"
$snap="$repo/polyana/codex-skills/packages/character-experiment/scripts/snapshot.py"
$art='C:/Polyana/Dolya/art'
$bl='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$ids=[ordered]@{F01="DI-0028@F01_v02_ink";F03="DI-0005@F03_v01_ink";K01="DI-0004@v01"}
if (!$Verify) {
    if (Test-Path -LiteralPath $Root) {throw 'Use a new folder'}
    New-Item -ItemType Directory $Root,"$Root/logs","$Root/godot" | Out-Null
    $runtime='C:/Polyana/Dolya/qa/Workshop01/runtime'
    Copy-Item "$runtime/Godot_v4.8-stable_win64*.exe","$runtime/_sc_" "$Root/godot/"
    & "$Root/godot/Godot_v4.8-stable_win64_console.exe" --audio-driver Dummy --version
}
foreach($k in $ids.Keys) {
    $id=$ids[$k]
    python -I -B -X utf8 $lib verify $id
    $manifest="$Root/logs/$k.snapshot.json"
    if($Verify){
        python -I -B -X utf8 $snap verify $art $manifest
        python -I -B -X utf8 $snap copy "$Root/source/$k" $manifest
        continue
    }
    $card=Get-Content -Encoding utf8 -Raw "$repo/polyana/ustye/library/catalog/$($id.Split('@')[0]).json" | ConvertFrom-Json
    $version=$card.versions | Where-Object rev -eq $id.Split('@')[1]
    $slots=@('glb','master','feet','basecolor','normal','orm')
    if($k -eq 'F03'){$slots+='grip'}
    $files=$version.files | Where-Object slot -In $slots
    if($files.Count -ne $slots.Count){throw "Slots $k"}
    $names=@($files.path)
    python -I -B -X utf8 $snap record $art $manifest @names
    $options=@($slots | ForEach-Object {'--slot'; $_})
    $target="$Root/source/$k"
    python -I -B -X utf8 $lib take $id $target @options | Out-File "$Root/logs/$k.take.txt" -Encoding utf8
    python -I -B -X utf8 $snap copy $target $manifest
    $blend="$target/$(($files | Where-Object slot -eq master).path)"
    & $bl -b --factory-startup --disable-autoexec $blend --python-exit-code 1 --python C:/Polyana/Tools/Seneschal/blend_paths.py | Tee-Object "$Root/logs/$k.paths.txt"
}
