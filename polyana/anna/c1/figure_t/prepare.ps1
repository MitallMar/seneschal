# Only for a fresh laboratory and target. Use PowerShell 7.
$ErrorActionPreference='Stop'
$root='C:/Polyana/00/03_Codex/Anna_C1'
$w='C:/Polyana/_work/Anna_T01'
$src="$root/UE59_Chin01B"
$lab="$w/Copy"
$rig=(Resolve-Path "$PSScriptRoot/../wardrobe01/rig01").Path
$engine="$HOME/Epic Games/UE_5.9/Engine"
$snapshot="$HOME/.codex/skills/character-experiment/scripts/snapshot.py"
if ((Test-Path $w) -or (Test-Path "$root/UE59_FigureT")) {throw 'Use a fresh laboratory and target'}
New-Item -ItemType Directory $w,$lab | Out-Null
python -I -B $snapshot record $src "$w/source.json" Config Content Scripts AnnaC1.uproject
if($LASTEXITCODE){throw 'source'}
foreach($p in 'Config','Content','Scripts','AnnaC1.uproject'){
    Copy-Item -LiteralPath "$src/$p" -Destination $lab -Recurse
}
python -I -B $snapshot copy $lab "$w/source.json"
if($LASTEXITCODE){throw 'copy'}
Copy-Item -LiteralPath "$rig/Source" -Destination $lab -Recurse
Copy-Item -LiteralPath "$PSScriptRoot/FigureGraph.cpp" -Destination "$lab/Source/AnnaLab"
$h="$lab/Source/AnnaLab/AnnaLab.h"
$decl=@'
    UFUNCTION(BlueprintCallable, Category="AnnaLab")
    static bool BuildFigure(class UAnimBlueprint* BP, USkeletalMesh* Mesh);
};
'@
(Get-Content $h -Raw).Replace('};',$decl)|Set-Content $h -Encoding utf8
$meta=Get-Content "$src/AnnaC1.uproject" -Raw|ConvertFrom-Json
$meta|Add-Member -NotePropertyName Modules -NotePropertyValue @(@{Name='AnnaLab';Type='Editor';LoadingPhase='Default'})
$meta|ConvertTo-Json -Depth 10 |Set-Content "$lab/AnnaC1.uproject" -Encoding utf8
New-Item -ItemType Directory "$lab/Saved/ChinQA"|Out-Null
$fit='C:/Polyana/_work/Anna_Fit01'
Copy-Item -LiteralPath "$fit/Body_t8.json","$fit/Body_a4T.json" -Destination $w
Get-ChildItem -LiteralPath $PSScriptRoot -Filter '*.py' -File|Copy-Item -Destination $w
python -B "$PSScriptRoot/tools.py" stage
if($LASTEXITCODE){throw 'launchers'}
& "$engine/Build/BatchFiles/Build.bat" AnnaC1Editor Win64 Development "-Project=$lab/AnnaC1.uproject" -WaitMutex -NoHotReloadFromIDE -MaxParallelActions=4 -NoEngineChanges
if($LASTEXITCODE){throw 'build'}
python -I -B $snapshot record $lab "$w/pre.json" Config Scripts Content AnnaC1.uproject Binaries Source
if($LASTEXITCODE){throw 'manifest'}
