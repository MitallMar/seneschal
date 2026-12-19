param(
    [Parameter(Mandatory)][string]$Lab,
    [Parameter(Mandatory)][ValidatePattern('^ue[A-Z][0-9]*$')][string]$Run,
    [string]$Editor="$HOME/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe",
    [switch]$Realtime
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $Lab).Path
if ($root -cne 'C:\Polyana\00\03_Codex\Humanoit02' -or ($Run -cnotmatch '^ue[A-Z][0-9]*$')) {throw 'Unexpected project or run'}
$uproject=(Resolve-Path -LiteralPath "$root/UE59/AnnaC1.uproject").Path
if ((Get-Content -LiteralPath $uproject -Raw|ConvertFrom-Json).EngineAssociation -ne '5.9'){throw 'Expected UE 5.9'}
if (Get-Process -Name UnrealEditor -ErrorAction SilentlyContinue){throw 'Another editor is running'}
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue){throw 'MCP port is in use'}
foreach ($f in @("logs/$Run.log","logs/$Run.pid","evidence/$Run")) {
    if (Test-Path -LiteralPath (Join-Path $root $f)) {throw 'Choose a new run'}
}
$flags=@($uproject,'/Engine/Maps/Entry','-RenderOffscreen','-NoTextureStreaming','-unattended','-NoSound','-NoSplash','-NoP4','-NoLiveCoding')
if (!$Realtime) { $flags+=@('-UseFixedTimeStep','-FPS=30') }
$flags+=@("-HumanoitLab=$Run","-abslog=$root/logs/$Run.log")
$proc=Start-Process -FilePath $Editor -ArgumentList $flags -WorkingDirectory $root -WindowStyle Hidden -PassThru
$proc.Id | Set-Content -LiteralPath "$root/logs/$Run.pid" -Encoding ASCII
$proc.Id
