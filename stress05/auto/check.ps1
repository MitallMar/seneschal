param([switch]$Quick)
$ErrorActionPreference="Stop"
$godot="C:/Deepseek/_tools/godot-4.8/Godot_v4.8-stable_win64_console.exe"
$dest=Join-Path $PSScriptRoot ("test-"+[guid]::NewGuid())
New-Item -ItemType Directory $dest | Out-Null
$out="$dest/routes.jsonl"
$extra=if($Quick){"quick"}else{$null}
& $godot --headless --path "$PSScriptRoot/dolya-3d" --log-file "$dest/godot.log" --quit-after 3 --script res://tests/hot.gd -- $out $extra *> "$dest/run.log"
if($LASTEXITCODE -or (Select-String 'ERROR|WARNING' "$dest/run.log")){Get-Content "$dest/run.log" -First 12;exit 1}
$data=@(Get-Content $out | ForEach-Object {$a=ConvertFrom-Json -InputObject $_ -NoEnumerate;foreach($i in 0,1){$r=$a[3][$i];[pscustomobject]@{pair=$a[0];mode=$i;jump=[math]::Round($r.jump,6);tick=$r.at;who=$r.who;sep=[math]::Round($r.minsep,5);bad=[bool]($r.unsafe_ticks -or $r.timeout -or $r.goal_error -gt .01 -or $r.minsep -lt .72)}}})
$expected=if($Quick){14}else{160}
$bad=@($data|Where-Object bad)
"routes=$($data.Count) unsafe_or_close=$($bad.Count) peak_over_20cm=$(@($data|Where-Object jump -gt .2).Count)"
$data|Sort-Object jump -Descending|Select-Object -First 6|ConvertTo-Json -Compress
if($bad.Count){$bad|Select-Object -First 4|ConvertTo-Json -Compress}
if($data.Count -ne $expected -or $bad.Count -or ($data|Where-Object jump -gt .2)){exit 2}
