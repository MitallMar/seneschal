# Rebuild from the approved Hound and the preserved local sample sheets. No inference.
param([Parameter(Mandatory)][string]$Work,
    [string]$Art='C:/Polyana/Dolya/art',
    [string]$Python='C:/Polyana/Dolya/art/ShiftI26/30-local/lab4/venv/Scripts/python.exe')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if(Test-Path -LiteralPath $Work){throw 'Use an unused folder'}
$root=Split-Path -Parent $PSScriptRoot
$book=Get-Content "$PSScriptRoot/verified.json" -Raw|ConvertFrom-Json
function Assert-StudyDigest([string]$file,[string]$expected){
 if((Get-FileHash -LiteralPath $file).Hash -ne $expected){throw "Check SHA-256 for $file"}
}
foreach($entry in $book.inputs.psobject.Properties){Assert-StudyDigest "$Art/Hound01/$($entry.Name)" $entry.Value}
foreach($entry in $book.reads.psobject.Properties){Assert-StudyDigest "$root/samples/$($entry.Name)" $entry.Value}
New-Item -ItemType Directory -Path "$Work/tmp"|Out-Null
$Work=(Resolve-Path $Work).Path
foreach($entry in $book.inputs.psobject.Properties){
 $copy="$Work/original/$($entry.Name)"
 New-Item -ItemType Directory -Force -Path (Split-Path $copy)|Out-Null
 Copy-Item -LiteralPath "$Art/Hound01/$($entry.Name)" -Destination $copy
 Assert-StudyDigest $copy $entry.Value
}
$env:OPENBLAS_NUM_THREADS='2'
$env:TMP=$env:TEMP="$Work/tmp"
& "$PSScriptRoot/compile.cmd" $Work
$base="$Work/original/30-surface/v05"
& $Python -I -B -X utf8 "$PSScriptRoot/material.py" $Work "$Work/v04" A B C
New-Item -ItemType Directory -Path "$Work/tex01/D"|Out-Null
Copy-Item "$root/samples/tex01_base_00001_.png" "$Work/tex01/D/albedo.png"
Copy-Item "$base/maps/2k/normal.png","$base/maps/2k/orm.png" "$Work/tex01/D"
& $Python -I -B -X utf8 "$PSScriptRoot/protect.py" $Work "$Work/fix01"
foreach($group in 'v04','tex01','fix01'){
 & $Python -I -B -X utf8 "$PSScriptRoot/pack.py" "$base/Hound-M-2k-v08.glb" "$Work/$group"
}
foreach($id in 'A','B','C','D','E'){
 $item=$book.labels.$id
 Assert-StudyDigest "$Work/$($item.version)/$id/Hound_$id.glb" $item.glb
}
'REPLAY PASS 5 GLB'
