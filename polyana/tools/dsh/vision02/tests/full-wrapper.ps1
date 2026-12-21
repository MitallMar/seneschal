# Run in a separate pwsh process against an isolated copy only. No listener or agent.
param([Parameter(Mandatory)][string]$Final)
$ErrorActionPreference='Stop'
$Final=(Resolve-Path -LiteralPath $Final).Path
$scratch=Join-Path $Final ('tests/wrapper-'+[guid]::NewGuid().ToString('N'))
$env:LOCALAPPDATA=$scratch
$env:CODEX_THREAD_ID=[guid]::NewGuid().ToString()
$serviceRoot="$scratch/SeneschalBridge12"
$stateDir="$serviceRoot/state"
New-Item -ItemType Directory -Path $stateDir -Force|Out-Null
$client="$serviceRoot/dsh-bridge.ps1"
Copy-Item -LiteralPath "$Final/bin/dsh-bridge.ps1" -Destination $client
$scriptText=Get-Content -LiteralPath "$Final/project/bridge.ps1" -Raw -Encoding utf8
if(!$scriptText.Contains('C:/DSHJobs/$qualified')){throw 'Unexpected wrapper'}
$scriptText=$scriptText.Replace('C:/DSHJobs/$qualified','$root/offline/$qualified').Replace('Local\SeneschalBridge12Submit','Local\VisionTest-'+[guid]::NewGuid().ToString('N'))
$entry="$scratch/bridge.ps1"
Set-Content -LiteralPath $entry -Value $scriptText -Encoding utf8
Set-Content "$scratch/meter.py" 'raise SystemExit(0)' -Encoding ascii
Set-Content "$scratch/task.txt" 'Describe the test fixture.' -Encoding ascii
$env:PYTHONDONTWRITEBYTECODE='1'
function Get-ScheduledTask {param([string]$TaskName) [pscustomobject]@{State="Running"}}
function Start-ScheduledTask {throw 'Never start any scheduled task'}
function Get-Process {param([int]$Id) [pscustomobject]@{ProcessName="codex"}}
@{server=1;socket=$entry}|ConvertTo-Json|Set-Content "$serviceRoot/runtime.json"
$health=@{version='1.2.1';default_model=@{provider='hf-sail'};required_services_ok=$true
    capabilities=@{notifications=@{supported=$true};vision=@{supported=$true;protocol=1;modes=@('single_image');media_types=@('image/png','image/jpeg');explicit_only=$true;default_mode='text';requires_input_id=$true}}}
foreach($ext in 'png','jpg','text') {
    $health.heartbeat_at=[datetime]::UtcNow.ToString('o')
    $health|ConvertTo-Json -Depth 6|Set-Content "$stateDir/health.json" -Encoding utf8
    $args1=@{Key="trial-$ext";TaskName="Offline";TaskFile="$scratch/task.txt"}
    if($ext -ne 'text'){
        $args1.Vision=$true
        $kind=if($ext -eq 'jpg'){'jpeg'}else{'png'}
        $args1.InputFile="$Final/tests/fixtures/vision-$kind.$ext"
    }
    $job=& $entry submit @args1
    if(!$job.accepted -or $job.repeated){throw 'unexpected enqueue'}
    $r=Get-Content -LiteralPath "$stateDir/jobs/$($job.job_id)/request.json" -Raw -Encoding utf8|ConvertFrom-Json
    if(!$r.result_dir.Replace('\','/').StartsWith($scratch.Replace('\','/'))){throw 'wrong destination'}
    if($ext -eq 'text'){if($r.vision){throw 'image on text'}}else{
        if($r.vision.input_id -ne 'in-001' -or $r.vision_protocol -ne 1 -or $r.input_files[0].sha256 -ne (Get-FileHash $args1.InputFile).Hash){throw 'mismatch'}
    }
    Write-Output "PASS wrapper -> client -> offline request: $ext"
}
