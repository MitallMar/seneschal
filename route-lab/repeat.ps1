#requires -Version 7.0
param(
    [Parameter(Mandatory)][string]$OutDir,
    [string]$Mask='C:/Polyana/Dolya/qa/Cavern14/blocked.bin',
    [int]$Seed=41079
)
$ErrorActionPreference='Stop'
$root=(New-Item -ItemType Directory -Force -Path $OutDir).FullName
$stage=Join-Path $root ('run-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage | Out-Null
if((Get-FileHash -LiteralPath $Mask).Hash -ne '1F20CD558918E2F4DAABBD4AF4C205699361D9B44E71E77B166EC136B0A03F20'){throw "Wrong Cavern14 mask"}
Copy-Item -LiteralPath $Mask -Destination (Join-Path $stage 'blocked.bin')
foreach($name in 'smoke','cases','oracle','probe','clearance','finish','solver','test'){
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot "$name.mjs") -Destination $stage
}
Push-Location -LiteralPath $stage
try{
    $result=& node --permission "--allow-fs-read=$stage" --max-old-space-size=1536 probe.mjs $Seed
    if($LASTEXITCODE -ne 0){throw "Route checks failed"}
    $report=$result | ConvertFrom-Json
    if(!$report.passed){throw "Incomplete report"}
    $result | Set-Content -Encoding utf8 -LiteralPath (Join-Path $stage 'results.json')
    $report.large
    Write-Output $stage
} finally {Pop-Location}
& node (Join-Path $PSScriptRoot 'build.mjs') (Join-Path $root 'Route01.html')
if($LASTEXITCODE -ne 0){throw "Viewer build failed"}
