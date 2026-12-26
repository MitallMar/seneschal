from pathlib import Path
import shutil,json,sys,hashlib
old,root=map(Path,sys.argv[1:3])
bench=root/'bench';bench.mkdir(parents=True,exist_ok=True)
src=Path(__file__).parent
for top in ['manifest','runs','mips','views','logs','tables','probe','review']:(root/top).mkdir(exist_ok=True)
for k in ['raw','bc','hq','geo','.godot/imported']:
    if not (bench/k).exists():shutil.copytree(old/'bench'/k,bench/k)
for f in ['project.godot','quarter.gd','quarter.tscn','hashes.json','bindings.json','export_presets.cfg','.godot/uid_cache.bin','.godot/.gdignore']:
    shutil.copyfile(old/'bench'/f,bench/f)
shutil.copyfile(src/'extract.gd',bench/'extract.gd')
h=json.loads((bench/'hashes.json').read_text('utf8'))
assert len(h)==41
for name in h:
    for mode in ('raw','bc','hq'):assert hashlib.sha256((bench/mode/name).read_bytes()).hexdigest()==h[name]
print('Source copy verified, 41x3 inputs')
