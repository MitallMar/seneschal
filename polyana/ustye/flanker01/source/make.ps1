param([Parameter(Mandatory)][string]$Work,[Parameter(Mandatory)][string]$Out,
    [string]$Blender="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Out){throw 'Use a new output folder'}
New-Item -ItemType Directory -Force "$Work/tmp"|Out-Null
$env:TMP=$env:TEMP="$Work/tmp"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OMP_NUM_THREADS="2"
$env:OPENBLAS_NUM_THREADS="2"
$clock=[Diagnostics.Stopwatch]::StartNew()
& $Blender --background --factory-startup --disable-autoexec -t 2 --python-exit-code 1 "$Work/donor/M.blend" -P "$PSScriptRoot/build.py" -- $Out --full --plates --no-join
if($LASTEXITCODE){throw "Blender exited $LASTEXITCODE"}
$clock.Stop()
$ms=$clock.ElapsedMilliseconds
if(!(Test-Path "$Out/Flanker.glb")){throw "Missing export"}
"TIME $ms ms" |Tee-Object -FilePath "$Out/timing.txt"
