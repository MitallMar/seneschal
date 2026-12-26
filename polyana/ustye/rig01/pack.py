"""Package the minimal trusted builder and the measured profiles for offline use."""
import sys,zipfile,json,hashlib
from pathlib import Path
src=Path(__file__).parent.parent
a,w=map(Path,sys.argv[1:])
with zipfile.ZipFile(a/'source/pilot.zip','x',zipfile.ZIP_DEFLATED) as z:
    for folder in ('rig01','gearparts01','bracer01'):
        for p in (src/folder).iterdir():
            if p.suffix in ('.py','.gd','.godot','.json','.html'):z.write(p,p.relative_to(src))
    for k in ('forge.py','finish/finish.py','icons.py','audit_mesh.py'):z.write(src/'hammer01'/k,'hammer01/'+k)
    z.write(a/'source/horn.npz','trophy02/horn.npz')
    for n in json.loads((src/'rig01/landmarks.json').read_text('utf8')):
        p=w/('sizesH' if n.startswith('orc') else 'sizesG')/(n+'.json')
        assert json.loads(p.read_text('utf8'))['incoming']==hashlib.sha256((a/n/'body.glb').read_bytes()).hexdigest()
        z.write(p,'sizes/'+p.name)
