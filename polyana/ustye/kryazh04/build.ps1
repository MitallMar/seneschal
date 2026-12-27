param([Parameter(Mandatory)][string]$Root,[Parameter(Mandatory)][string]$Out)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if ((Test-Path $Root) -or (Test-Path $Out)) {throw 'Use two new folders'}
$env:OPENBLAS_NUM_THREADS='1'
$nk='C:/Polyana/_work/Ustye/Kryazh04/env/Scripts/python.exe'
$b='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$s='polyana/ustye/creatures01'
$k=$PSScriptRoot
$t="$Root/model"
New-Item -ItemType Directory "$Root/Studio"|Out-Null
& $nk -I -B -X utf8 "$k/build_shape.py" $t
& $nk -I -B -X utf8 "$k/patina.py" $t $t 2048
$opts=@('-b','--factory-startup','--disable-autoexec','--threads','5','--python-exit-code','1','--python')
& $b @opts "$s/blender/build.py" -- $t $t
& $b @opts "$s/blender/reopen.py" -- $t "$t/body.blend" "$t/body.glb" $t
& $nk -I -B -X utf8 -c "import sys;sys.path.insert(0,sys.argv[1]);from forge.engine import sample,runtime;from pathlib import Path;d=Path(sys.argv[2]).resolve();out=d/'godot';out.mkdir();print(sample(runtime(d.parent,Path('C:/Deepseek/_tools/godot-4.8')),out,d,d/'body.glb'))" $s $t
& $nk -I -B -X utf8 "$k/audit.py" $t
& $b @opts "$k/fold_check.py" -- $t
& $b @opts "$k/portrait.py" -- $t "$Root/Studio" 1640 studio '.766,.427,.875;1.570796,.014,.89;0,.064,.884;0,1.562,.899;3.141593,.079,.883'
& $nk -I -B -X utf8 "$k/pack.py" film $t "$Root/shots"
& $nk -I -B -X utf8 "$k/pack.py" issue $t "$Root/Studio" $Out
python -I -B -X utf8 "$s/verify.py" $Out
