param([Parameter(Mandatory)][ValidateSet("Stage","Live")]$Mode,[Parameter(Mandatory)][ValidatePattern('^run[0-9]+$')]$Run)
$ErrorActionPreference='Stop'
$root='C:/Polyana/_work/AnnaForest01'
$dest="$root/$Mode"
$proj=if($Mode -eq 'Stage'){"$root/Copy/Polyana.uproject"}else{"C:/Polyana/Unreal/Forest59_1212/Polyana.uproject"}
if(!(Test-Path $proj) -or (Get-Process UnrealEditor -ErrorAction SilentlyContinue)){throw 'Missing project or editor busy'}
if(Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue){throw 'MCP is busy'}
New-Item -ItemType Directory "$dest/$Run" | Out-Null
$editor="$HOME/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe"
$proc=Start-Process -FilePath $editor -ArgumentList "$proj /Game/Polyana/Maps/L_TerrainTest -dx12 -NoSplash -NoSound -NoThrottle -RenderOffscreen -unattended -NoLiveCoding -NoP4 -AnnaForest01$Mode -abslog=$dest/$Run/log.txt" -WindowStyle Hidden -PassThru
$proc.Id | Set-Content "$dest/pid" -Encoding ascii
$proc.Id
$proc.WaitForExit()
$proc.ExitCode
