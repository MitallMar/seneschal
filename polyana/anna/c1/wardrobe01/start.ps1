param([Parameter(Mandatory)][ValidatePattern('^\w+$')]$id)
$ErrorActionPreference='Stop'
$w=$PSScriptRoot
$uproject=(Resolve-Path "$w/../UE59_Wardrobe01/AnnaC1.uproject").Path
$editor="$HOME/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe"
if(Get-Process UnrealEditor -ErrorAction SilentlyContinue){throw 'Editor already open'}
if(Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue){throw 'MCP is busy'}
New-Item -ItemType Directory "$w/$id" | Out-Null
$proc=Start-Process -FilePath $editor -ArgumentList "$uproject /Game/Tests/L_Anna_C1 -RenderOffscreen -NoTextureStreaming -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding -UseFixedTimeStep -FPS=60 -AnnaWardrobe01 -abslog=$w/$id/log.txt" -WindowStyle Hidden -PassThru
$proc.Id | Set-Content "$w/pid" -Encoding ascii
$proc.Id
$proc.WaitForExit()
$proc.ExitCode
