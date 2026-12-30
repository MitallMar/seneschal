$tools = Join-Path $PSScriptRoot 'tools'
$env:BLOOD_CACHE_DIR = Join-Path $PSScriptRoot 'cache'
$env:BLOOD_CC = Join-Path $tools 'llvm/bin/clang.exe'
$env:PATH = "$(Join-Path $tools 'bin');$(Join-Path $tools 'llvm/bin');$env:PATH"
