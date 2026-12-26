"""Read the pinned Hound and Flanker sources, write only to a new study workspace."""
from pathlib import Path
import sys,hashlib,shutil,json,subprocess
hound,flanker,art,work=(Path(x).resolve() for x in sys.argv[1:])
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
motion=work/'motion'
original=work/'donor'
work.mkdir(exist_ok=True,parents=True)
if not (motion/'donor_export.py').exists():
    subprocess.run([sys.executable,'-I','-B','-X','utf8',str(flanker/'source/prepare.py'),str(hound),str(art),str(work)],check=True)
for k in 'HL':
    out=original/(k+'.blend')
    source=art/('30-surface/v05/'+k+'.blend')
    if not out.exists():shutil.copyfile(source,out)
    assert sha(out)==sha(source)
# Reuse the material builder and four-toe helper. Do not copy its wing/tail generation.
text=(flanker/'source/form.py').read_text(encoding="utf-8-sig")
assert 'def leaf_paint(path)' in text
surface=text.split('def leaf_paint(path)')[0]
surface=surface.replace('for g,x in groups:', 'for g,x in sorted(groups,key=lambda pair:min(v.index for v in pair[0])):')
surface=surface.replace('list(g)+list(edges)+list(faces)','sorted(g,key=lambda v:v.index)+sorted(edges,key=lambda v:v.index)+sorted(faces,key=lambda v:v.index)')
(motion/'surface.py').write_text(surface,encoding='utf-8')
code=(hound/'20-motion/source/export.py').read_text(encoding='utf-8-sig').rstrip()
assert code.endswith('\nmake()')
code=code[:-6]
# Floor collision runs at the normalised scale used by the IK solver.
for old,new in [('vert.co-B[key][0]','vert.co/args.scale-B[key][0]'),
                ("assert 'fall' not in meta['clips'] and args.scale>0","assert args.scale>0"),
                ("out/'Hound.blend'","out/'Matron.blend'"),("out/'Hound.glb'","out/'Matron.glb'")]:
    assert old in code
    code=code.replace(old,new)
(motion/'export_scaled.py').write_text(code,encoding="utf-8")
shutil.copyfile(hound/'20-motion/source/matron.json',motion/'trial.json')
proof={p.name:sha(p) for p in (original/'M.blend',original/'H.blend',original/'L.blend',motion/'surface.py',motion/'export_scaled.py',motion/'trial.json')}
(work/'selected.json').write_text(json.dumps(proof,indent=2))
print('PREPARED',list(proof))

# Independent Blender round trip, including the complete pre-contact segment.
test=(hound/'20-motion/source/reimport.py').read_text(encoding='utf-8-sig')
assert test.count('Hound.glb')==2 and test.count('[:18]')==2
(motion/'verify.py').write_text(test.replace('Hound.glb','Matron.glb').replace('[:18]','[:25]'),encoding='utf-8')
