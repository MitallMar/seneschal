# Windows, fresh directory only. Requires uv, git, hf, ffmpeg and an NVIDIA GPU.
param([Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference = 'Stop'
foreach ($name in 'uv','git','hf','ffmpeg') {Get-Command $name | Out-Null}
if (Test-Path -LiteralPath $Root) { throw 'Choose a new directory for the voice installation.' }
$Root = (New-Item -ItemType Directory -Path $Root).FullName
$env:PYTHONUTF8='1'
$env:PYTHONNOUSERSITE='1'
$env:UV_HTTP_TIMEOUT='600'
$env:UV_LINK_MODE='copy'
function Invoke-VoiceSetupStep {
    $program = $args[0]
    $params = $args[1..($args.Count-1)]
    & $program @params
    if ($LASTEXITCODE -ne 0) {throw "Setup failed at $program $params"}
}
$py = "$Root/env/Scripts/python.exe"
Invoke-VoiceSetupStep uv venv --python 3.12 "$Root/env"
Invoke-VoiceSetupStep git init "$Root/ComfyUI"
Invoke-VoiceSetupStep git -C "$Root/ComfyUI" fetch --depth 1 https://github.com/Comfy-Org/ComfyUI.git fb5f03bf629f7e359afcaa609d041de790beb2c1
Invoke-VoiceSetupStep git -C "$Root/ComfyUI" checkout --detach FETCH_HEAD
Invoke-VoiceSetupStep $py "$PSScriptRoot/fetch_seed.py" $Root
Invoke-VoiceSetupStep $py "$PSScriptRoot/models.py" $Root --fetch
Invoke-VoiceSetupStep uv pip install --python $py --index-url https://download.pytorch.org/whl/cu128 --no-deps torch==2.8.0 torchaudio==2.8.0 torchvision==0.23.0
Get-Content "$PSScriptRoot/requirements-win.txt" | Where-Object { $_ -notmatch '^(torch|torchaudio|torchvision)==' } | Set-Content "$Root/cpu-packages.txt" -Encoding ASCII
Invoke-VoiceSetupStep uv pip install --python $py --no-deps -r "$Root/cpu-packages.txt"
$wheel = 'voxcpm-2.0.3-py3-none-any.whl'
$info = Invoke-RestMethod https://pypi.org/pypi/voxcpm/2.0.3/json
$download = $info.urls | Where-Object { $_.filename -eq $wheel }
Invoke-WebRequest -Uri $download.url -OutFile "$Root/src/$wheel"
if ((Get-FileHash "$Root/src/$wheel").Hash -ne '24da58a30d094a9e9a7ead450ae9cffda0d31eaeba620b61ad99179dd87e486b') { throw 'Wheel hash mismatch' }
Invoke-VoiceSetupStep uv pip install --python $py --no-deps "$Root/src/$wheel"
Invoke-VoiceSetupStep $py "$PSScriptRoot/deploy.py" $Root
Write-Output "Run Start_Anna_Voice.cmd, then use env\Scripts\python.exe tools\verify.py to generate the demo inputs."
