param([Parameter(Mandatory)][string]$Work,[Parameter(Mandatory)][string]$Comfy,
      [Parameter(Mandatory)][string]$Models,[int]$Port=8197)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$Work/server").Path
if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue){throw 'Use a free port'}
if ($root -match '\s'){throw 'Use a work path without spaces'}
$loc=(Resolve-Path $Models).Path.Replace('\','/')
@"
hound_look:
  base_path: '$loc'
  diffusion_models: diffusion_models
  text_encoders: text_encoders
  vae: vae
"@|Set-Content "$root/shared.yaml" -Encoding utf8
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONUTF8='1'
$env:TMP=$env:TEMP="$Work/tmp"
$env:TORCHINDUCTOR_CACHE_DIR="$root/torchcache"
$env:OMP_NUM_THREADS='2'
$flags=@('-B','-u','-X','utf8','main.py','--listen','127.0.0.1','--port',"$Port",
 '--base-directory',$root,'--user-directory',"$root/user",'--input-directory',"$root/input",
 '--output-directory',"$root/output",'--temp-directory',"$root/temp",
 '--extra-model-paths-config',"$root/shared.yaml",'--disable-auto-launch','--disable-manager-ui',
 '--disable-all-custom-nodes','--offline','--disable-assets','--disable-metadata','--preview-method','none')
if(Test-Path "$root/finish"){throw 'Use a fresh work directory'}
$proc=Start-Process -FilePath "$Comfy/.venv/Scripts/python.exe" -WindowStyle Hidden -WorkingDirectory $Comfy -ArgumentList $flags -RedirectStandardOutput "$root/stdout.log" -RedirectStandardError "$root/stderr.log" -PassThru
$proc.Id|Set-Content "$root/service.pid"
while(!$proc.WaitForExit(1500)){
 if(Test-Path "$root/finish"){
  $q=Invoke-RestMethod "http://127.0.0.1:$Port/queue" -TimeoutSec 5
  if(!$q.queue_running.Count -and !$q.queue_pending.Count){
   $proc.Kill($true)
   $proc.WaitForExit()
   "Stopped private instance $($proc.Id)"
   exit 0
  }
 }
}
throw "Comfy exited with $($proc.ExitCode)"
