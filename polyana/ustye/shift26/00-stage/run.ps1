param([string]$Mode='check',[string]$Scene='res://capture.gd',[string]$Label='test',[string[]]$Orders=@(),[int]$Seconds=120,[string]$Project='Etude')
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$exe=Join-Path $root 'godot/Godot_v4.8-stable_win64_console.exe'
$env:TEMP=Join-Path $root 'tmp'
$env:TMP=$env:TEMP
$target=Join-Path $root $Project
if(!(Test-Path "$root/godot/_sc_") -or !(Test-Path "$target/project.godot")){throw 'Missing private Godot or project'}
$out=Join-Path $root "frames/$Label"
$log=Join-Path $root "logs/$Label-$Mode"
$opt=@('--audio-driver','Dummy','--path',$target)
switch ($Mode) {
'import' { $opt+=@('--headless','--import') }
'check' { $opt+=@('--headless','--script',$Scene) }
'smoke' { $opt+=@('--headless','--quit-after','10') }
'shoot' {
    if(Test-Path $out){throw 'Choose a new shoot label'}
    New-Item -ItemType Directory -Path $out|Out-Null
    $opt+=@('--windowed','--single-window','--position','-3800,-2400','--resolution','1920x1080','--disable-vsync','--script',$Scene)
}
default {throw 'Expected import, check, smoke or shoot'}
}
if($Mode -in 'shoot','check'){$opt+=@('--',$out.Replace('\','/'))+$Orders}
if(($opt | Where-Object {$_ -match '\s'})){throw 'Use paths and shot IDs without spaces'}
$proc=Start-Process -FilePath $exe -ArgumentList $opt -WindowStyle Hidden -RedirectStandardOutput "$log.out" -RedirectStandardError "$log.err" -PassThru
if(!$proc.WaitForExit($Seconds*1000)){
  $proc.Kill($true)
  throw "Timeout $Label"
}
$errLines=Select-String -Path "$log.out","$log.err" -Pattern 'ERROR|WARNING|SCRIPT ERROR|Parse Error|^Failed|failed=[1-9]|ERROR:'
if($proc.ExitCode -ne 0 -or $errLines){
  $errLines | Select-Object -First 12 -ExpandProperty Line
  Get-Content "$log.err" -Tail 10
  if($proc.ExitCode -ne 0 -or ($errLines | Where-Object Line -Match 'ERROR|Parse Error|^Failed|failed=[1-9]')){throw "Failed $Label, see $log"}
}
Get-Content "$log.out" | Where-Object {$_ -match '^(QA |SHOT |PASS |CAL |SUMMARY |SCALE |GPU |VERIFY )'} | Select-Object -Last 9
if($Mode -eq 'shoot' -and !(Get-ChildItem "$out/*.png")){throw 'No captures'}
