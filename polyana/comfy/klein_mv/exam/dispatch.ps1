# Local operator starts this dispatcher for one approved batch, no general shell access.
param([Parameter(Mandatory)][string]$Packet,[Parameter(Mandatory)][string]$Name)
$ErrorActionPreference="Stop"
if($Name -cnotmatch '^[a-z0-9_-]+$'){throw "invalid batch"}
$items=Join-Path $Packet 'items.json'
$sealed=Get-Content "$Packet/sealed.json" -Raw -Encoding utf8|ConvertFrom-Json -AsHashtable
foreach($file in 'spec.json','items.json','plan-answer.txt'){
    if((Get-FileHash -LiteralPath (Join-Path $Packet $file)).Hash -ne $sealed[$file]){throw 'packet changed'}
}
if((Get-FileHash "$PSScriptRoot/items.json").Hash -ne $sealed['items.json']){throw 'unexpected artist file'}
if((Get-Content "$Packet/plan-answer.txt" -Raw -Encoding utf8|ConvertFrom-Json).command -cne 'PREPARE_OBSERVE'){throw 'unexpected command'}
if(Test-Path "outputs/$Name"){throw 'duplicate batch'}
$runner=Join-Path (Split-Path $PSScriptRoot) 'five/run.ps1'
& $runner prepare -Name $Name -Items $items
& $runner observe -Name $Name
