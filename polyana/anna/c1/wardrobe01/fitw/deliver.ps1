$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$w='C:/Polyana/_work/Anna_FitW'
$a='C:/Polyana/00/03_Codex/Anna_C1'
$ss="$HOME/.codex/skills/character-experiment/scripts/snapshot.py"
$dst="$a/UE59_FitW"
$src="$a/UE59_FigureW"
New-Item -ItemType Directory $dst,"$w/final","$a/FitW","$a/FitW/Scene" | Out-Null
foreach($n in 'Content','Config','Scripts','AnnaC1.uproject'){Copy-Item "$src/$n" $dst -Recurse}
python -B $ss copy $dst C:/Polyana/_work/Anna_Ribs01/target.json
New-Item -ItemType Directory "$dst/Content/Wardrobe","$dst/Content/BenchAnna" | Out-Null
foreach($n in 'M_Sleeves','M_TravelWeave','M_TravelPBR','OutfitW','T_Travel','T_Travel_metallic','T_Travel_normal','T_Travel_roughness'){
 Copy-Item "$w/Copy/Content/Wardrobe/$n.uasset" "$dst/Content/Wardrobe/"
}
foreach($n in 'WalkStable','MF_Unarmed_Jog_Fwd'){
 Copy-Item "$w/Copy/Content/BenchAnna/$n.uasset" "$dst/Content/BenchAnna/"
}
Copy-Item "$w/Copy/Content/Tests/L_Anna_C1.umap" "$dst/Content/Tests/" -Force
Copy-Item "$a/Fit02/input" "$a/FitW" -Recurse
foreach($n in 'start.ps1','mcp.py','quit.py','traits.py'){
 (Get-Content "$w/$n" -Raw).Replace('C:/Polyana/_work/Anna_FitW/Copy', $dst).Replace('$w/Copy/AnnaC1.uproject',"$dst/AnnaC1.uproject").Replace('OutfitC','OutfitW').Replace('AnnaFit01','AnnaFitWReview') | Set-Content "$w/final/$n" -Encoding utf8
}
New-Item -ItemType Directory "$dst/Content/Python" | Out-Null
Copy-Item "$w/init_unreal.py" "$dst/Content/Python/"
python -B $ss record $dst "$w/target.json" Content Config Scripts AnnaC1.uproject
pwsh -NoProfile -File "$w/final/start.ps1" test
