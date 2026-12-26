param([Parameter(Mandatory)][string]$Work,[Parameter(Mandatory)][string]$Out,
    [ValidateSet('H','M','L')][string]$Level='M',[string]$Master='',
    [string]$Blender="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $Out){throw 'Use a new output folder'}
New-Item -ItemType Directory -Force "$Work/tmp"|Out-Null
$env:TMP=$env:TEMP="$Work/tmp"
$env:PYTHONDONTWRITEBYTECODE="1"
$env:OMP_NUM_THREADS="2"
$env:OPENBLAS_NUM_THREADS="2"
$clock=[Diagnostics.Stopwatch]::StartNew()
$more=@()
if($Master){$more+=@('--reference',"$Master/motion.json")}
& $Blender --background --factory-startup --disable-autoexec -t 2 --python-exit-code 1 "$Work/donor/$Level.blend" -P "$PSScriptRoot/build.py" -- $Out --full --plates --no-join @more
if($LASTEXITCODE){throw "Blender exited $LASTEXITCODE"}
$clock.Stop()
if(!(Test-Path "$Out/Matron.glb")){throw "Missing export"}
"TIME $($clock.ElapsedMilliseconds) ms" |Tee-Object -FilePath "$Out/timing.txt"
