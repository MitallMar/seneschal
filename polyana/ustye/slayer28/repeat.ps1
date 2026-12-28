param($d,$p,$bl,$sc)
$ErrorActionPreference='Stop'
foreach($n in 0..5){
 $order=if($n%2){'B','S'}else{'S','B'}
 foreach($r in $order){
  $watch=[Diagnostics.Stopwatch]::StartNew()
  & $bl -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 --python "$p/finish.py" -- $d $r $sc finish *> "$d/$r/full$n.log"
  if($LASTEXITCODE){throw "failed $r $n"}
  $watch.Elapsed.TotalSeconds.ToString([cultureinfo]::InvariantCulture)|Set-Content "$d/$r/wall$n.txt"
 }
}
foreach($r in 'S','B'){
 & $bl -b -t 6 --factory-startup --disable-autoexec --python-exit-code 1 --python "$p/studio.py" -- "$d/$r" *> "$d/$r/render.log"
 if($LASTEXITCODE){throw "studio $r"}
}
