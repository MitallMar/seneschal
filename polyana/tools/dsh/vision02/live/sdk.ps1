param([Parameter(Mandatory)][string]$Plugin)
$ErrorActionPreference='Stop'
$manifest=Get-Content "$PSScriptRoot/../manifest.json" -Raw|ConvertFrom-Json -AsHashtable
foreach($file in 'vision.js','bridge.js'){
    $path="$Plugin/lib/$file"
    if((Get-FileHash $path).Hash -ne $manifest.overlay_sha256["plugin/lib/$file"]){throw "Unexpected $file"}
}
# The public Harness LLM service wraps the adapter's resolveModel method.
foreach($file in 'vision.js','bridge.js'){
    $path="$Plugin/lib/$file"
    (Get-Content $path -Raw).Replace('llm.resolveModel','llm.resolveModelInfo') | Set-Content $path -NoNewline -Encoding utf8
}
