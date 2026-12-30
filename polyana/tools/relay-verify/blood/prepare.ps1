# Dot-source in PowerShell from the blood directory. Only stages files and sets process variables.
. "$PSScriptRoot/../env.ps1"
$env:BLOOD_CACHE_DIR = Join-Path $PSScriptRoot 'cache'
$env:TEMP = Join-Path $PSScriptRoot 'tmp'
$env:TMP = $env:TEMP
$env:BLOOD_NO_VERDICT_CACHE = '1'
& {
    $ErrorActionPreference = 'Stop'
    Push-Location -LiteralPath $PSScriptRoot
    try {
        New-Item -ItemType Directory -Force -Path cache,tmp,build,build/app | Out-Null
        Copy-Item -LiteralPath workspace.blood -Destination build -Force
        Copy-Item -LiteralPath app/package.blood,app/main.blood -Destination build/app -Force
        Copy-Item -LiteralPath verify -Destination build -Recurse -Force
    } finally {
        Pop-Location
    }
}
