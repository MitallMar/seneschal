param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$Root=(Resolve-Path -LiteralPath $Root).Path
$Python="$Root/.venv/Scripts/python.exe"
if (Test-Path "$Root/sealed") {throw 'Use a new lab for another series'}
function Invoke-CaptureStage([string]$Name,[string[]]$Params) {
    & $Python -I -B -X utf8 "$PSScriptRoot/$Name.py" $Root @Params
    if ($LASTEXITCODE -ne 0) {throw "Stage failed $Name"}
}
Invoke-CaptureStage readfilm @('valid')
Invoke-CaptureStage observations @('calibrate')
Invoke-CaptureStage series @('sealed','freeze')
Invoke-CaptureStage readfilm @('check')
Invoke-CaptureStage capture @('sealed')
Invoke-CaptureStage readfilm @('sealed')
Invoke-CaptureStage observations @('sealed')
Invoke-CaptureStage series @('sealed','plan')
Invoke-CaptureStage series @('sealed','IK')
