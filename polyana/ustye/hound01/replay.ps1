# Rebuild the rigged game meshes and the packaged GLB without touching input files.
# Run in a separate PowerShell 7 process on Windows.
param([Parameter(Mandatory)][string]$Destination,[string]$Donor,
    [string]$Blender='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if(Test-Path -LiteralPath $Destination){throw 'Use an empty new directory'}
$root=(New-Item -ItemType Directory -Path $Destination).FullName
foreach($role in '10-master','20-motion','30-surface') {
    $out=New-Item -ItemType Directory -Path "$root/$role/source"
    foreach($f in Get-ChildItem -LiteralPath "$PSScriptRoot/$role/source" -File){
        if($f.Extension -in '.py','.json','.h','.cpp','.cmd','.ps1','.md'){
            Copy-Item -LiteralPath $f.FullName -Destination $out.FullName
        }
    }
}
if($Donor){
    Copy-Item -LiteralPath "$Donor/static" -Destination "$root/20-motion/donor/static" -Recurse
    Copy-Item -LiteralPath "$Donor/manifest.json" -Destination "$root/20-motion/donor/manifest.json"
}
Set-Location $root
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OMP_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='1'
$env:TMP=$env:TEMP=(New-Item -ItemType Directory -Path "$root/tmp").FullName
function Invoke-StudyBlender {
    & $Blender --background --factory-startup --disable-autoexec -t 2 --python-exit-code 1 @args
    if($LASTEXITCODE){throw "Blender exited $LASTEXITCODE"}
}
if(!$Donor){python -I -B -X utf8 20-motion/source/fetch.py}
foreach($entry in (Get-Content -Raw -Encoding utf8 20-motion/donor/manifest.json | ConvertFrom-Json)){
    if($entry.file.StartsWith('static/') -and (Get-FileHash -LiteralPath ("20-motion/donor/"+$entry.file)).Hash -ne $entry.sha256){
        throw "Unexpected source data for $($entry.file)"
    }
}
Invoke-StudyBlender -P 20-motion/source/sample.py
Invoke-StudyBlender -P 10-master/source/hound.py '--' 10-master/v05
Invoke-StudyBlender 10-master/v05/Hound.blend -P 30-surface/source/atlas.py '--' 10-master/v05/atlas
Invoke-StudyBlender 10-master/v05/atlas/CageAtlas.blend -P 10-master/source/sculpt.py '--' 10-master/v05/sculpt3b 3
Invoke-StudyBlender 10-master/v05/sculpt3b/Master.blend -P 10-master/source/dense.py -P 10-master/source/measure.py
pwsh -NoProfile -File 30-surface/source/build.ps1 -Output v05 -SkipProof -Blender $Blender
Invoke-StudyBlender 30-surface/v05/H.blend -P 20-motion/source/export.py '--' 20-motion/v07/H --full
foreach($level in 'H','M','L'){
    $dest="20-motion/v08/$level"
    Invoke-StudyBlender "30-surface/v05/$level.blend" -P 20-motion/source/export.py '--' $dest --full --plates --reference 20-motion/v07/H/motion.json
    Invoke-StudyBlender -P 20-motion/source/reimport.py '--' $dest --strict --sub 4
}
python -I -B -X utf8 20-motion/source/compare.py 20-motion/v08
python -I -B -X utf8 30-surface/source/pack.py 20-motion/v08/M/Hound.glb 30-surface/v05
Invoke-StudyBlender -P 30-surface/source/pack.py '--' 30-surface/v05/Hound-M-2k-v08.glb
Get-FileHash 30-surface/v05/Hound-M-2k-v08.glb | Select-Object -ExpandProperty Hash
Write-Output 'PASS Hound rebuild'
