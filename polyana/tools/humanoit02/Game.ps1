# Fixed game-mode comparisons on saved levels. Require the editor to be closed first.
param(
    [Parameter(Mandatory)][string]$Lab,
    [Parameter(Mandatory)][ValidatePattern('^game[A-Z][0-9]*$')][string]$Run,
    [string]$Editor="$HOME/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe",
    [ValidateSet('pilot','full','pair')][string]$Series='pilot',
    [ValidateRange(1,5)][int]$Blocks=1
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path -LiteralPath $Lab).Path
if ($root -cne 'C:\Polyana\00\03_Codex\Humanoit02' -or ($Run -cnotmatch '^game[A-Z][0-9]*$')) {throw 'Unexpected project or run'}
$uproject=(Resolve-Path -LiteralPath "$root/UE59/AnnaC1.uproject").Path
if ((Get-Content -LiteralPath $uproject -Raw|ConvertFrom-Json).EngineAssociation -ne '5.9'){throw 'Expected UE 5.9'}
$catalog=Get-Content "$PSScriptRoot/residents.json" -Raw -Encoding utf8|ConvertFrom-Json
$cases=@('TownLineup','TownCrowd')
if($Series -eq 'pilot'){$cases=@('TownLineup')}
if($Series -eq 'pair'){$cases+=@('OnlyR01Milax10','OnlyR01Milax48','Empty10','Empty48')}
if($Series -eq 'full'){
    $cases+=@('Empty10','Empty48')
    foreach($r in $catalog){$cases+=@("Only$($r.id)x10","Only$($r.id)x48")}
}
$dest="$root/evidence/$Run"
if(Test-Path -LiteralPath $dest){throw 'Choose a new run'}
foreach($case in $cases){
    if($case -cnotmatch '^(TownLineup|TownCrowd|Empty(10|48)|OnlyR[0-9]{2}[a-zA-Z]+x(10|48))$'){throw $case}
    $map=Get-Item -LiteralPath "$root/UE59/Content/Townsfolk/$case.umap"
    if($map.LinkType -or $map.Length -lt 1000){throw $case}
}
$null=New-Item -Path $dest -ItemType Directory
$null=Get-Random -SetSeed 19122026
$jobs=@()
for($block=0;$block -lt $Blocks;$block++){
    $order=Get-Random -InputObject $cases -Count $cases.Count
    foreach($case in $order){
        $tag=('{0}_{1:d3}_{2}' -f $Run,$jobs.Count,$case)
        $jobs+=[PSCustomObject]@{tag=$tag;name=$case;block=$block}
    }
}
ConvertTo-Json -InputObject $jobs -Depth 4|Set-Content -LiteralPath "$dest/plan.json" -Encoding utf8NoBOM
$csv="$root/UE59/Saved/Profiling/CSV"
foreach($task in $jobs){
    $tag=$task.tag
    $case=$task.name
    if(Test-Path -LiteralPath "$csv/$tag.csv"){throw 'Capture already exists'}
    if(Get-CimInstance Win32_Process -Filter "name='UnrealEditor.exe'"){throw 'Another Unreal process is running'}
    if(Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue){throw 'MCP port is in use'}
    $cmd=@('DisableAllScreenMessages','r.DynamicRes.OperationMode 0','r.ScreenPercentage 100','r.MotionBlurQuality 0',
        'r.DepthOfFieldQuality 0','r.AntiAliasingMethod 2','r.BloomQuality 0','r.EyeAdaptationQuality 0',
        't.MaxFPS 0','r.VSync 0','t.IdleWhenNotForeground 0')
    if($Series -eq 'pilot'){$cmd+=@("shot -nosuffix filename=$dest/$tag.png")}
    $cmd+=@("csvprofile startfile=$tag",'csvprofile frames=1200')
    $flags=@($uproject,"/Game/Townsfolk/$case",'-game','-RenderOffscreen','-NoTextureStreaming','-unattended',
        '-NoSound','-NoSplash','-NoP4','-NoLiveCoding','-NoVSync','-Windowed','-ResX=1920','-ResY=1080','-ForceRes',
        "-TownBench=$tag","-abslog=$dest/$tag.log",'-ExitAfterCsvProfiling',('-ExecCmds="'+($cmd -join ',')+'"'))
    $tag|Set-Content -LiteralPath "$dest/progress.txt"
    $proc=Start-Process -FilePath $Editor -ArgumentList $flags -WorkingDirectory $root -WindowStyle Hidden -PassThru
    $proc.Id|Set-Content -LiteralPath "$dest/$tag.pid" -Encoding ASCII
    if(-not $proc.WaitForExit(165000)){throw "Timeout. Check the exact process and log before intervening: $tag"}
    if($proc.ExitCode -ne 0){throw "Unreal exited $($proc.ExitCode), $tag"}
    if(-not (Test-Path -LiteralPath "$csv/$tag.csv")){throw "Profile not written: $tag"}
    $log=Get-Content "$dest/$tag.log" -Raw -Encoding utf8
    if(-not $log.Contains('Log file closed') -or -not $log.Contains("/Game/Townsfolk/$case")){throw "Unexpected log for $tag"}
    Write-Output "ok $tag"
}
$jobs.Count|Set-Content -LiteralPath "$dest/complete.txt" -Encoding ASCII
