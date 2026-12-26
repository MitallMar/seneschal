param([Parameter(Mandatory)][string]$Work,
    [string]$Art='C:/Polyana/Dolya/art',
    [string]$Python='C:/Polyana/Dolya/art/ShiftI26/30-local/lab4/venv/Scripts/python.exe',
    [string]$Blender='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe',
    [switch]$GlbOnly)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if(Test-Path -LiteralPath $Work){throw 'Use a fresh work directory'}
$inputs=Get-Content "$PSScriptRoot/inputs.json" -Raw|ConvertFrom-Json
New-Item -ItemType Directory -Path "$Work/tmp","$Work/review"|Out-Null
$Work=(Resolve-Path $Work).Path
$env:TMP=$env:TEMP="$Work/tmp"
$env:OPENBLAS_NUM_THREADS="2"
$env:OMP_NUM_THREADS="2"
foreach($pair in $inputs.psobject.Properties){
    if($GlbOnly -and $pair.Name.EndsWith('.blend')){continue}
    $file=Join-Path $Art $pair.Name
    if((Get-FileHash -LiteralPath $file).Hash -ne $pair.Value){throw "Check $file"}
    $dest=Join-Path "$Work/original" $pair.Name
    New-Item -ItemType Directory -Force (Split-Path $dest)|Out-Null
    Copy-Item -LiteralPath $file -Destination $dest
    if((Get-FileHash -LiteralPath $dest).Hash -ne $pair.Value){throw "Copy $file"}
}
$driver="$Work/original/HoundLook01/source/coords.cmd"
Copy-Item -LiteralPath "$PSScriptRoot/coords.cmd" -Destination $driver
& $driver $Work
& $Python -I -B -X utf8 "$PSScriptRoot/family.py" $Work "$Work/v02"
$ref=Get-Content "$PSScriptRoot/../checks.json" -Raw|ConvertFrom-Json
foreach($p in @(@('M','Hound'),@('F','Flanker'),@('T','Matron'))){
    $id,$name=$p
    if((Get-FileHash "$Work/v02/$name/$name.glb").Hash -ne $ref.models.$id.sha256){throw "Output differs for $id"}
}
$flags=@('--background','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1')
if(!$GlbOnly){& $Blender @flags -P "$PSScriptRoot/native.py" -- "$Work/original" "$Work/v02"}
& $Blender @flags -P "$PSScriptRoot/blender_check.py" -- "$Work/original" "$Work/v02"
'PASS Borzye replay'
