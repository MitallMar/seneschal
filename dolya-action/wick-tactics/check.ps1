[CmdletBinding()]
param([string]$Project='C:/Polyana/_work/Ustye/WickTactics01/project',
    [Parameter(Mandatory)][string]$Report,
    [string]$Godot='C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe',
    [string]$Release,
    [string]$Audit,
    [switch]$SkipWindows)
$ErrorActionPreference='Stop'
$Project=(Resolve-Path -LiteralPath $Project).Path
if (!(Test-Path -LiteralPath "$Project/.wick-tactics") -or (Get-Content -Raw -LiteralPath "$Project/.wick-tactics").Trim() -ne 'WickTactics01') {throw 'Expected WickTactics01 directory'}
if ((Get-FileHash -LiteralPath "$Project/level.bin").Hash -ne '694408A87CD4ED829CB52BE743AD1AA971B09BDAFE83B395EAB3D26DA3B44962') {throw 'Level mismatch'}
$Report=[IO.Path]::GetFullPath($Report)
if(Test-Path -LiteralPath $Report){throw 'Use a new report directory'}
[void][IO.Directory]::CreateDirectory($Report)
$proof="$env:APPDATA/Dolya_WickTactics01/proof"
$summary='WICK_WINDOW checks=99 failures=0'
function Invoke-WickCheck([string]$id,[string]$program,[string]$options,[string]$pattern,[switch]$Window){
    $log=Join-Path $Report "$id.log"
    $arguments="--audio-driver Dummy --log-file `"$log`" $options"
    $start=[DateTime]::UtcNow
    $proc=Start-Process -FilePath $program -WindowStyle Hidden -PassThru -ArgumentList $arguments -RedirectStandardOutput "$log.out" -RedirectStandardError "$log.err"
    if (!$proc.WaitForExit(240000)) {throw "Timeout. Check $($proc.Id)"}
    $proc.WaitForExit()
    $exitCode=$proc.ExitCode
    $exitCode | Set-Content -Encoding ascii -LiteralPath "$log.code"
    $data=Get-Content -Encoding utf8 -Raw -LiteralPath $log
    $out=Get-Content -Encoding utf8 -Raw -LiteralPath "$log.out"
    $errors=Get-Content -Encoding utf8 -Raw -LiteralPath "$log.err"
    if ($exitCode -ne 0 -or $errors -or "$data $out" -match 'ERROR:|WARNING:|WICK_FAIL|WICK_UI|SCRIPT ERROR|^FAIL ') {throw "Check $log and its streams"}
    $last=($data.Trim() -split "\r?\n")[-1]
    if ($pattern -and $last -notmatch $pattern){throw "Missing summary $pattern in $log"}
    if($Window){
        if($Audit) {
            python -I -B -X utf8 $Audit $log --window --exit-code $exitCode --summary $summary
            if ($LASTEXITCODE) {throw "Window audit rejected $id"}
        }
        $dest=Join-Path $Report $id
        [void][IO.Directory]::CreateDirectory($dest)
        $matchesList=[regex]::Matches($data,'WICK_FRAME ([0-9]+-[a-z]+) \(')
        if($matchesList.Count -ne 16){throw "Wrong frame count in $id"}
        foreach($m in $matchesList){
            $f=Get-Item -LiteralPath (Join-Path $proof ($m.Groups[1].Value+'.png'))
            if ($f.Length -lt 10000 -or $f.LastWriteTimeUtc -lt $start) {throw 'Stale or empty screenshot'}
            Copy-Item -LiteralPath $f.FullName -Destination $dest
        }
    }
    Write-Output "$id · exit $exitCode · $last"
}
$proj="--path `"$Project`""
if(!$Release){
    Invoke-WickCheck 'import' $Godot "$proj --headless --import" ''
    Invoke-WickCheck 'boot' $Godot "$proj --headless --quit-after 7" ''
    foreach ($case in 'geometry','rules','series') {
        Invoke-WickCheck $case $Godot "$proj --headless --quit-after 2500 --script res://tests/$case.gd" '^(GEOMETRY|WICK_RULES|WICK_SERIES).*failures=0$'
    }
    Copy-Item -LiteralPath "$env:APPDATA/Dolya_WickTactics01/series.json" -Destination $Report
}
if(!$SkipWindows) {
    $bin=if ($Release){(Resolve-Path -LiteralPath $Release).Path}else{$Godot}
    if($Release){$proj=''}
    foreach($size in '1600x900','1024x768'){
        Invoke-WickCheck "window-$size" $bin "$proj --position -4100,-3400 --windowed --resolution $size --fixed-fps 30 --quit-after 9000 -- --wick-check --fixed" '^WICK_WINDOW checks=99 failures=0$' -Window
    }
}
