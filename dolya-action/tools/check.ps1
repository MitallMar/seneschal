[CmdletBinding()]
param([Parameter(Mandatory)][string]$Project,
      [Parameter(Mandatory)][string]$Report,
      [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe',
      [string]$Exe,
      [switch]$Windows)
$ErrorActionPreference='Stop'
$Project=(Resolve-Path -LiteralPath $Project).Path
if (!(Test-Path -LiteralPath "$Project/.action01")) {throw 'Expected tools/stage.ps1 output'}
if (Test-Path -LiteralPath $Report) {throw 'Choose a new report directory'}
$Report=(New-Item -ItemType Directory -Path $Report).FullName
function Test-ActionReport([string]$Log,[int]$Exit,[string]$Marker) {
    $data=Get-Content -Encoding utf8 -Raw -LiteralPath $Log
    if ($Exit -ne 0 -or $data -match 'ERROR:|FAIL |WARNING:|SCRIPT ERROR|^UI ' -or $data -notmatch $Marker) {
        throw "Failed [$Exit] $Log"
    }
    ($data.Trim() -split "\r?\n")[-1]
}
function Test-ActionLogic([string]$Test,[string]$Marker,[string]$Flag='') {
    $log=Join-Path $Report ($Test+$Flag+'.log')
    $opt=@('--audio-driver','Dummy','--headless','--path',$Project,'--quit-after','1800','--script',"res://tests/$Test.gd")
    if ($Flag) {$opt+=@('--',$Flag)}
    & $Godot @opt *> $log
    Test-ActionReport $log $LASTEXITCODE $Marker
}
function Test-ActionWindow([string]$Name,[string]$Path,[string]$Mode,[string]$Size,[string]$Marker) {
    $log=Join-Path $Report ($Name+'.log')
    $env:DOLYA_ACTION_REVIEW=Join-Path $Report $Name
    $argsGame="--audio-driver Dummy --position -4300,-3500 --resolution $Size --fixed-fps 30 --quit-after 15000 --log-file `"$log`" $Mode"
    $proc=Start-Process -FilePath $Path -WindowStyle Hidden -PassThru -ArgumentList $argsGame -RedirectStandardOutput "$log.out" -RedirectStandardError "$log.err"
    if (!$proc.WaitForExit(300000)) {throw "Timeout. Check $($proc.Id) before retrying."}
    Test-ActionReport $log $proc.ExitCode $Marker
}
$oldSave=$env:DOLYA_SAVE_PROBE
$oldReview=$env:DOLYA_ACTION_REVIEW
try {
    $env:DOLYA_SAVE_PROBE=Join-Path $Report 'state'
    Test-ActionLogic 'ground_check' 'RESULT legs .* fails 0'
    Test-ActionLogic 'guide_check' 'GUIDE failures 0'
    Test-ActionLogic 'journey_check' 'JOURNEY checks .* fails 0'
    Test-ActionLogic 'save_check' 'SAVE checks .* fails 0'
    Test-ActionLogic 'battle_check' 'BATTLE_RESULT .* failures=0' '--flank'
    Test-ActionLogic 'foley_check' 'FOLEY_RESULT .* failures=0'
    Test-ActionLogic 'actors_check' 'ACTORS checks .* failures 0'
    Test-ActionLogic 'expedition_check' 'EXPEDITION_RESULT .* failures=0'
    Test-ActionLogic 'errands_check' 'ERRAND_RESULT .* failures=0'
    Test-ActionLogic 'errands_check' 'ERRAND_RESULT .* failures=0' '--west'
    if ($Windows) {
        Test-ActionWindow 'review' $Godot "--path `"$Project`" --script res://tests/review.gd" '1600x900' 'REVIEW checks .* failures 0'
        Test-ActionWindow 'patrol' $Godot "--path `"$Project`" --script res://tests/patrol.gd" '1600x900' 'PATROL .* fails 0'
    }
    if ($Exe) {
        Test-ActionWindow 'full' $Exe '-- --verify-action' '1600x900' 'ACTION checks .* failures 0'
        Test-ActionWindow 'small' $Exe '-- --verify-action --brief' '1024x768' 'ACTION checks .* failures 0'
    }
} finally {
    $env:DOLYA_SAVE_PROBE=$oldSave
    $env:DOLYA_ACTION_REVIEW=$oldReview
}
