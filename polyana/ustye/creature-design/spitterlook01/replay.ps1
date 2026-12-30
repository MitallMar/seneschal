# PowerShell 7. Use a fresh M6 subfolder. Never write into a source project.
param([Parameter(Mandatory)][string]$Work,[Parameter(Mandatory)][string]$Samples,
      [Parameter(Mandatory)][string]$Py,[Parameter(Mandatory)][string]$Blender,
      [Parameter(Mandatory)][string]$Godot,[Parameter(Mandatory)][string]$PathsCheck,
      [switch]$MapsOnly)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($Work)
$base=Join-Path $root 'Looks'
$parent=Split-Path -Parent $root
$original=Join-Path $parent 'Valve01/Test01'
$here=$PSScriptRoot
$report=Get-Content -LiteralPath "$here/checks.json" -Raw -Encoding utf8 | ConvertFrom-Json
if(Test-Path -LiteralPath $root){throw 'Use a new folder'}
function Assert-SpitterFile([string]$File,[string]$Hash) {
    if((Get-FileHash -LiteralPath $File).Hash -ne $Hash){throw "Different input or result $File"}
}
Assert-SpitterFile "$original/Spitter.glb" $report.original
Assert-SpitterFile "$original/Valve.blend" '72f4bfca42bce56641586ecba1277294e744d519da9332c8d86953033dcf3980'
Assert-SpitterFile "$parent/Bellows01/P17/solution.npz" '322dd9c8360a07fee176a4bb15310ad7501666aeaf1d33f2aa0473bf81e72c17'
New-Item -ItemType Directory -Path "$root/samples","$base/O","$base/review" | Out-Null
foreach($p in $report.samples.psobject.Properties){
    $path=Join-Path $Samples ($p.Name+'.png')
    Assert-SpitterFile $path $p.Value
    Copy-Item -LiteralPath $path -Destination "$root/samples/"
}
function Invoke-SpitterPython([string]$Script,[string[]]$Params) {
    & $Py -I -B -X utf8 "$here/$Script" @Params
    if($LASTEXITCODE){throw "Python $Script $Params"}
}
function Invoke-SpitterScene([string]$Key,[string]$Step){
    $scene=if($Step -in 'save','base' -or $Key -eq 'O'){"$original/Valve.blend"}else{"$base/$Key/Spitter.blend"}
    $flags=@('-b','--factory-startup','--disable-autoexec','-t','6',$scene,'--python-exit-code','1','--python')
    if($Step -eq 'paths'){
        & $Blender @flags $PathsCheck *> "$base/$Key/paths.log"
    }else{
        & $Blender @flags "$here/studio.py" -- "$base/$Key" $Step *> "$base/$Key/$Step.log"
    }
    if($LASTEXITCODE){throw "Blender $Key $Step"}
}
Invoke-SpitterPython skin.py @($root,'Looks','A','B')
foreach($key in 'A','B'){
    foreach($p in $report.$key.maps.psobject.Properties){
        Assert-SpitterFile "$base/$key/$($p.Name.Substring(3)).png" $p.Value
    }
}
Assert-SpitterFile "$base/B/Wrinkle.png" $report.wrinkle
'MAPS OK'
if($MapsOnly){return}
Copy-Item -LiteralPath "$original/Spitter.glb" -Destination "$base/O/"
Invoke-SpitterScene O base
foreach($key in 'O','A','B'){
    if($key -ne 'O'){
        Invoke-SpitterScene $key save
        Invoke-SpitterScene $key check
        Invoke-SpitterScene $key paths
        Assert-SpitterFile "$base/$key/Spitter.glb" $report.$key.glb
    }
    Invoke-SpitterPython '../spitter01/port.py' @($base,$Godot,$key,'import')
    Invoke-SpitterScene $key render
}
Invoke-SpitterPython screen.py @($base,$Godot,'setup')
foreach($name in 'Close','Game','Motion','Film','Fold','Sweep'){
    $mode=if($name -eq 'Close'){'details'}else{$name.ToLowerInvariant()}
    Invoke-SpitterPython screen.py @($base,$Godot,$mode,$name)
}
Invoke-SpitterPython viewer.py @($base,$Godot,'control')
Invoke-SpitterPython boards.py @($base)
Invoke-SpitterPython film.py @($base)
Invoke-SpitterPython film.py @($base,'sweep')
Invoke-SpitterPython audit.py @($base)
Invoke-SpitterPython compact.py @($root,'make')
$base=Join-Path $root 'Compact'
Copy-Item -LiteralPath "$original/Spitter.glb" -Destination "$base/O/"
foreach($key in 'O','A','B'){
    if($key -ne 'O'){
        Invoke-SpitterScene $key save
        Invoke-SpitterScene $key check
        Invoke-SpitterScene $key paths
        Invoke-SpitterScene $key render
    }
    Invoke-SpitterPython '../spitter01/port.py' @($base,$Godot,$key,'import')
}
Invoke-SpitterPython screen.py @($base,$Godot,'setup')
Invoke-SpitterPython screen.py @($base,$Godot,'game','Game')
Invoke-SpitterPython compact.py @($root,'check')
Copy-Item -LiteralPath "$here/index.html" -Destination "$root/Looks/"
'LOOKS OK'