[CmdletBinding(DefaultParameterSetName='Existing')]
param(
    [Parameter(Mandatory,ParameterSetName='Existing',Position=0)][string]$Workspace,
    [Parameter(Mandatory,ParameterSetName='New')][switch]$NewJob,
    [string]$TaskName
)
$ErrorActionPreference='Stop'
$source='C:/Polyana/Tools/Seneschal/DeepSeek/profile'
if (!(Test-Path -LiteralPath "$source/AGENTS.md")) {throw 'Local DeepSeek profile missing'}
if ($NewJob) {
    # Never change permissions of an existing project or its parents.
    $root='C:\DSHJobs'
    if (!(Test-Path -LiteralPath $root)) { New-Item -ItemType Directory -Path $root | Out-Null }
    if ((Get-Item -LiteralPath $root).Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'DSHJobs must be a physical directory'
    }
    $Workspace=Join-Path $root ('job-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Workspace | Out-Null
    $owner=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    & "$env:SystemRoot\System32\icacls.exe" $Workspace /grant "${owner}:(OI)(CI)F" | Out-Null
    if ($LASTEXITCODE) { throw 'Cannot prepare DSH job permissions' }
}
$dest=(Resolve-Path -LiteralPath $Workspace).Path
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
if ($NewJob) { $dest }
