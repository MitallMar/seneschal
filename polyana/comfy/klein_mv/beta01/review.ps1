#requires -Version 7.0
param([switch]$Send,[ValidateRange(1,7)][int]$First=1)
$ErrorActionPreference='Stop'
$root="$PWD/outputs/gear07beta"
$km=Split-Path $PSScriptRoot
$checked=@()
foreach($i in 1..7){
    $d="$root/beta4/case$i"
    if((Get-FileHash "$d/task.txt").Hash -ne (Get-FileHash "$PWD/outputs/gear07a-review/case$i/task.txt").Hash){throw 'Changed brief'}
    if((Get-FileHash "$d/views.png").Hash -ne (Get-Content "$root/locked-inputs.json" -Raw|ConvertFrom-Json).$i){throw 'Changed sheet'}
    if($Send -and $i -ge $First){
        & "$km/gear02/dispatch.ps1" -Item $i -Iteration 0 -BetaFour
    }
    if(Test-Path "$d/job.txt"){$checked+=$i}
}
"Recorded jobs: $($checked.Count)"
