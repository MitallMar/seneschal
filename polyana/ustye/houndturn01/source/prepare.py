"""Create an isolated solver from the repository. Never modify previous rig builders."""
import sys,json,hashlib,shutil
from pathlib import Path
src,art,work=map(Path,sys.argv[1:])
work.mkdir(parents=True,exist_ok=True)
solver=work/'motion'
solver.mkdir(exist_ok=True)
(work/'tmp').mkdir(exist_ok=True)
(work/'donor').mkdir(exist_ok=True)
checks={}
for name in ['Borzye01/v02/Hound/Hound.glb','Borzye01/v02/Hound/Hound.blend','Borzye01/v02/Hound/motion.json','Hound01/20-motion/donor/samples.json']:
    a=art/name;b=work/'original'/name
    b.parent.mkdir(parents=True,exist_ok=True)
    if not b.exists():shutil.copyfile(a,b)
    assert a.read_bytes()==b.read_bytes()
    checks[name]=hashlib.sha256(a.read_bytes()).hexdigest()
    if name.endswith('samples.json'):shutil.copyfile(b,work/'donor/samples.json')
for f in ['anatomy.py','clips.py','rest.json','export.py']:
    text=(src/f).read_text(encoding="utf-8-sig")
    checks[f]=hashlib.sha256(text.encode()).hexdigest()
    if f=='anatomy.py':
        # The older loop reused the preceding leg's reach for hind-leg fold.
        # Evaluate the current leg only for the new clips, leaving baked actions untouched.
        assert text.count('pitch+=fold*fade(line.z,')==1
        text=text.replace('pitch+=fold*fade(line.z,','pitch+=fold*fade((toe-u).z,')
    if f=='export.py':
        assert text.rstrip().endswith('\nmake()')
        text=text.rstrip()[:-6]
        f='export_turn.py'
    (solver/f).write_text(text,encoding="utf-8")
(work/'sources.json').write_text(json.dumps(checks,indent=2))
print('verified',len(checks))
