#requires -Version 7.0
param([ValidateSet('install','start','send','doctor','stop')][string]$Action='doctor',
      [ValidateRange(1,7)][int]$First=1,[ValidateRange(1,7)][int]$Last=7)
$ErrorActionPreference='Stop'
$live=(Resolve-Path 'polyana/tools/dsh/vision02/live').Path
$lab="$PWD/outputs/gear07pixal"
$suffix='Pixal07121'
$runtime="$env:LOCALAPPDATA/Seneschal$suffix"
if($Action -eq 'install'){
    $code=(Get-Content "$live/install.ps1" -Raw).Replace('Direct121',$suffix).Replace('$PSScriptRoot','$live')
    & ([scriptblock]::Create($code)) -Final (Resolve-Path 'outputs/bridge-vision02/replay/final').Path -Route direct
    return
}
if(!$env:CODEX_THREAD_ID -or (Get-Content "$runtime/owner.txt" -Raw).Trim() -ne $env:CODEX_THREAD_ID){throw 'Wrong owner'}
if($Action -eq 'stop'){& "$runtime/bridge.ps1" stop -ConfirmIdle;return}
if($Action -ne 'send'){& "$runtime/bridge.ps1" $Action;return}
$base=Get-Content "$PSScriptRoot/../gear02/dispatch.ps1" -Raw
$dispatch=[scriptblock]::Create($base.Replace('Direct121',$suffix).Replace('gear07beta/beta4','gear07pixal').Replace('gear07beta','gear07pixal').Replace('MV Beta 4','Pixal single'))
foreach($i in $First..$Last){
    $folder="$lab/case$i"
    $stamp=Get-Content "$folder/lock.json" -Raw|ConvertFrom-Json
    if((Get-FileHash "$folder/views.png").Hash -ne $stamp.image -or
       (Get-FileHash "$folder/task.txt").Hash -ne $stamp.task -or
       (Get-FileHash "outputs/gear07a-review/case$i/task.txt").Hash -ne $stamp.task){throw 'Changed packet'}
    & $dispatch -Item $i -Iteration 0 -BetaFour
    "Case $i finished"
}
