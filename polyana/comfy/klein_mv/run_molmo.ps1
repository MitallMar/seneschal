# Execute after hf download. Read-only with respect to the weights and original PNGs.
param([Parameter(Mandatory)][string]$Destination,[switch]$VerifyOnly)
$ErrorActionPreference="Stop"
$root=Join-Path $env:LOCALAPPDATA 'Seneschal\Views\Molmo3'
$python=Join-Path $root 'venv\Scripts\python.exe'
$images=Join-Path $env:LOCALAPPDATA 'Comfy-Desktop\ComfyUI-Shared\input\Seneschal\Vision01'
$hashes=@(
'ceef280c623a195159e773c247571e1744b513b7e7424769e264c7e9d19213d4',
'acccf88ee1d981cf4fc2e5d5318dbefc4e845fd095ccfb716c1f9b042337842a',
'e88eb8e5a58f74c8fd66d830d43d0f0f0e6d4c92cf08a20f0e0208f677e69b17',
'eac9da5ff22bc62cf2eecc4c037fc4d6d3ac1cc4a71f178364c3f3c71997e920')
foreach($i in 1..4){
    $path=Join-Path $root "model\model-0000$i-of-00004.safetensors"
    if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $hashes[$i-1]) {throw "Mismatch: $path"}
    Write-Output "Verified shard $i"
}
if($VerifyOnly){return}
& $python -I -B -X utf8 "$PSScriptRoot/vision_bench.py" $images $Destination --model "$root/model"
if ($LASTEXITCODE -ne 0) {throw "Benchmark failed: $LASTEXITCODE"}
