param([Parameter(Mandatory)][string]$Workspace, [string]$TaskName)
$ErrorActionPreference='Stop'
$source='C:/Polyana/Tools/Seneschal/DeepSeek/profile'
$dest=(Resolve-Path -LiteralPath $Workspace).Path
if (!(Test-Path -LiteralPath "$source/AGENTS.md")) {throw 'Local DeepSeek profile missing'}
$items=@('AGENTS.md','DEEPSEEK_MEMORY.md','library')
foreach($item in $items){
    if(Test-Path -LiteralPath (Join-Path $dest $item)){throw "Profile collision for $item"}
}
foreach($item in $items){
    Copy-Item -LiteralPath (Join-Path $source $item) -Destination $dest -Recurse
}

if (!$TaskName) {
    $TaskName = Split-Path $dest -Leaf
    if ($TaskName -eq 'worker') { $TaskName = Split-Path (Split-Path $dest -Parent) -Leaf }
}
& python -B -X utf8 "$PSScriptRoot/meter.py" register $dest $TaskName
if ($LASTEXITCODE) { Write-Warning 'DeepSeek meter registration failed' }
