# Download only the five public safetensors used by this test, then compare their SHA-256.
param(
    [Parameter(Mandatory)][string]$Root,
    [ValidateSet('vace','fun','both')][string]$Model='both'
)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$Root=[IO.Path]::GetFullPath($Root)
foreach($folder in @($Root,"$Root/logs","$Root/weights")){
    if (!(Test-Path -LiteralPath $folder)){New-Item -ItemType Directory -Path $folder | Out-Null}
}
$env:HF_HOME="$Root/hf"
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN='1'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:HF_HUB_DISABLE_XET='1'
$env:HF_HUB_DOWNLOAD_TIMEOUT='600'
$env:HF_HUB_ETAG_TIMEOUT='50'
$weights=@{
    'split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors'='c3355d30191f1f066b26d93fba017ae9809dce6c627dda5f6a66eaa651204f68'
}
if($Model -ne 'fun'){
    $weights['split_files/diffusion_models/wan2.1_vace_1.3B_fp16.safetensors']='640ccc0577e6a5d4bb15cd91b11b699ef914fc55f126c5a1c544e152130784f2'
    $weights['split_files/vae/wan_2.1_vae.safetensors']='2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b'
}
function Get-WanWeights([string]$Repo,[string]$Rev,[string[]]$Files){
    $missing=@($Files | Where-Object {!(Test-Path -LiteralPath "$Root/weights/$_")})
    if($missing.Count){
        hf download $Repo @missing --revision $Rev --local-dir "$Root/weights" --max-workers 3
    }
    foreach($name in $Files){
        $sha=(Get-FileHash -LiteralPath "$Root/weights/$name" -Algorithm SHA256).Hash
        if($sha -ne $weights[$name]){throw "Unexpected file $name"}
        Write-Output "SHA256 OK $name"
    }
}
Get-WanWeights 'Comfy-Org/Wan_2.1_ComfyUI_repackaged' 'ddc3310a3aea914622253a6ef0f14b114ef62f3d' @($weights.Keys)
if($Model -ne 'vace'){
    $weights=@{
        'split_files/diffusion_models/wan2.2_fun_control_5B_bf16.safetensors'='ace4718a7c87ee3e5606a68ab79142c4395e81aece76b8120bc886f0fbbe1d16'
        'split_files/vae/wan2.2_vae.safetensors'='e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156'
    }
    Get-WanWeights 'Comfy-Org/Wan_2.2_ComfyUI_Repackaged' '5df3a4a3ed0628002308022198249dbbbd045d09' @($weights.Keys)
}
