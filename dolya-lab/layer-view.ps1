#requires -Version 7.0
param(
    [string]$Destination=(Join-Path $PSScriptRoot 'bin/Layer02'),
    [string]$Pack,
    [string]$Study,
    [string]$Timeline,
    [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe'
)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath($Destination)
$project=Join-Path $PSScriptRoot 'LayerView'
if ((Test-Path -LiteralPath $root) -and (Get-ChildItem -LiteralPath $root -Force)) {
    throw 'Choose an empty output directory'
}
$maps=Join-Path $root 'pack'
[IO.Directory]::CreateDirectory($maps) | Out-Null
& "$PSScriptRoot/layers.ps1" -Destination $root
foreach ($s in 1901,7,3262) {
    if ($Pack) {
        foreach ($d in 1..10) {
            Copy-Item -LiteralPath (Join-Path $Pack "$s-$d.lyr") -Destination $maps
        }
    } else {
        & "$root/Strata.exe" --seed $s --out $maps --year
        if ($LASTEXITCODE) {throw "Generation failed for seed $s"}
    }
    & python -I -B -X utf8 "$PSScriptRoot/Strata/verify.py" $maps $s --year
    if ($LASTEXITCODE) {throw "Verification failed for seed $s"}
}
if ($Study) {
    $data=Get-Content -Raw -Encoding utf8 -LiteralPath $Study | ConvertFrom-Json
    if ($data.schema -ne 'dolya.seasons/1' -or $data.rows.Count -ne 10) {throw 'Expected a study table'}
    Copy-Item -LiteralPath $Study -Destination "$root/study.json"
} else {
    $results=Join-Path $root 'roads.csv'
    & python -I -B -X utf8 "$PSScriptRoot/Strata/year.py" $maps $results --seeds 3 --table "$root/study.json"
    if ($LASTEXITCODE) {throw 'Annual overview'}
}
if ($Timeline) {
    $timelineData=Get-Content -Raw -Encoding utf8 -LiteralPath $Timeline | ConvertFrom-Json
    $studyData=Get-Content -Raw -Encoding utf8 -LiteralPath "$root/study.json" | ConvertFrom-Json
    if ($timelineData.schema -ne 'dolya.months/1' -or $timelineData.rows.Count -ne 5 -or
        @($timelineData.seeds | Where-Object {$_ -notin $studyData.seeds}).Count) {
        throw 'Monthly observations must belong to the same study'
    }
    Copy-Item -LiteralPath $Timeline -Destination "$root/months.json"
}
function Invoke-LayerGodot([string[]]$Options) {
    $log=& $Godot --audio-driver Dummy --headless --path $project @Options 2>&1
    $code=$LASTEXITCODE
    $log | Write-Output
    if ($code -or ($log -match 'ERROR:|SCRIPT ERROR')) {throw "Godot failed: $Options"}
    if ($Options -contains '--audit' -and !($log -match 'LAYER02 READY')) {throw 'No startup confirmation'}
}
Invoke-LayerGodot @('--import')
Invoke-LayerGodot @('--quit-after','5','--',"--data=$root",'--audit')
Invoke-LayerGodot @('--export-release','Windows Desktop',"$root/Layer02.exe")
if (!(Test-Path "$root/Layer02.exe")) {throw 'Godot export'}
$link=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $root 'Ярусы 02.lnk'))
$link.TargetPath=Join-Path $root 'Layer02.exe'
$link.Arguments='--audio-driver Dummy'
$link.WorkingDirectory=$root
$link.Save()
Write-Output "$root/Layer02.exe"
