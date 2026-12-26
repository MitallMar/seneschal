param([string]$Art='C:/Polyana/Dolya/art',[string]$Name='Strata01')
$ErrorActionPreference='Stop'
$base="$Art/Concept01/Этюд"
$dst="$Art/$Name/Etude"
if(Test-Path $dst){throw "Existing project $dst"}
New-Item -ItemType Directory -Path $dst,"$dst/kits","$dst/animals","$Art/$Name/frames","$Art/$Name/views","$Art/$Name/source" | Out-Null
foreach($file in 'still.gd','cloth.gdshader','silt.gdshader','water.gdshader','plinth.gdshader','rocks','art','people','props','materials'){
  Copy-Item -LiteralPath "$base/$file" -Destination $dst -Recurse
}
$animal="$Art/ShiftI26/30-local/ready/K01/засада/v01/K01.glb"
if((Get-FileHash $animal).Hash -ne '2fa3b722b5ab04e4567a8582e33c708179ff94739ebb84695b1a0f5e70413be4'){throw 'K01'}
Copy-Item $animal "$dst/animals/K01_v01.glb"
Copy-Item "$Art/ShiftI26/00-stage/Etude/animals/K01_v01.glb.import" "$dst/animals"
(Get-Content -Raw "$base/project.godot").Replace('shore.tscn','lab.tscn').Replace('Две зарубки · этюд','Порода и жила 01').Replace('window/stretch/mode=',"window/size/window_width_override=1440`nwindow/size/window_height_override=810`nwindow/stretch/mode=") | Set-Content -Encoding utf8NoBOM "$dst/project.godot"
Copy-Item "$PSScriptRoot/lab.tscn" $dst
