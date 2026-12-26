# Rebuild the donor inputs on a private copy. Keep the final Flanker build identical in both branches.
param([Parameter(Mandatory)][string]$HoundSources,[Parameter(Mandatory)][string]$Work,
      [Parameter(Mandatory)][string]$Original,[string]$Blender="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if(Test-Path $Work){throw 'Use a new folder'}
$root=(New-Item -ItemType Directory -Path $Work).FullName
$Original=(Resolve-Path $Original).Path
foreach($role in '10-master','20-motion','30-surface'){
    $dir=New-Item -ItemType Directory -Path "$root/$role/source"
    foreach($fi in Get-ChildItem "$HoundSources/$role/source" -File){
        if($fi.Extension -in ('.py','.cpp','.h','.cmd','.json','.ps1')){Copy-Item $fi.FullName $dir.FullName}
    }
}
Set-Location $root
$env:TMP=$env:TEMP=(New-Item "$root/tmp" -ItemType Directory).FullName
$env:OPENBLAS_NUM_THREADS='2'
$env:OMP_NUM_THREADS='2'
$env:PYTHONDONTWRITEBYTECODE='1'
$flags=@('--background','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','1')
New-Item -ItemType Directory -Path "$root/donor" | Out-Null
Copy-Item "$Original/donor/samples.json" "$root/donor/"
Copy-Item "$Original/motion" "$root/motion" -Recurse
$clock=[Diagnostics.Stopwatch]::StartNew()
& $Blender @flags -P 10-master/source/hound.py -- 10-master/v05
$shape=$clock.ElapsedMilliseconds
& $Blender @flags 10-master/v05/Hound.blend -P 30-surface/source/atlas.py -- 10-master/v05/atlas
& $Blender @flags 10-master/v05/atlas/CageAtlas.blend -P 10-master/source/sculpt.py -- 10-master/v05/sculpt3b 3
$sculpt=$clock.ElapsedMilliseconds
pwsh -NoProfile -File 30-surface/source/build.ps1 -Output v05 -SkipProof -Blender $Blender
$clock.Stop()
$paint=$clock.ElapsedMilliseconds
Copy-Item 30-surface/v05/M.blend donor/
Copy-Item 30-surface/v05/maps/2k donor/2k -Recurse
$matches=@{}
foreach($key in 'M.blend','2k/albedo.png','2k/normal.png','2k/orm.png'){
    $matches[$key]=((Get-FileHash "donor/$key").Hash -eq (Get-FileHash "$Original/donor/$key").Hash)
    if($key -ne 'M.blend' -and !$matches[$key]){throw "Texture mismatch $key"}
}
[ordered]@{cage=$shape;atlas_and_sculpt=$sculpt-$shape;surface=$paint-$sculpt;preparation=$paint;matches=$matches} |ConvertTo-Json | Set-Content "$root/benchmark.json" -Encoding utf8
Get-Content "$root/benchmark.json"
