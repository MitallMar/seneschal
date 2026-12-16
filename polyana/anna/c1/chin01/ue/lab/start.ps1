param([Parameter(Mandatory)][ValidatePattern('^\w+$')]$id,[ValidateSet("control","install","play","probe","light")]$task)
$ErrorActionPreference='Stop'
$w=$PSScriptRoot
$pr="$w/../../../Anna_C1/UE59_ChinLab"
$uproject=(Resolve-Path "$pr/AnnaC1.uproject").Path
$editor="$HOME/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe"
if(Get-Process UnrealEditor -ErrorAction SilentlyContinue){throw 'Editor already open'}
if(Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue){throw 'MCP is busy'}
New-Item -ItemType Directory "$w/$id" | Out-Null
if($task -eq "control"){$task="play"}
Copy-Item "$w/$task.py" "$w/$id/task.py"
Copy-Item "$w/driver.py" "$w/$id/driver.py"
$proc=Start-Process -FilePath $editor -ArgumentList "$uproject /Engine/Maps/Entry -RenderOffscreen -NoTextureStreaming -unattended -NoSound -NoSplash -NoP4 -NoLiveCoding -UseFixedTimeStep -FPS=60 -AnnaChin=$id -abslog=$w/$id/log.txt" -WindowStyle Hidden -PassThru
$proc.Id | Set-Content "$w/$id/pid" -Encoding ascii
$proc
