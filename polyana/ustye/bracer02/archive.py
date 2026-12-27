"""Stage an independent, reproducible E18 source bundle with the verified pilot maps."""
import hashlib,json,sys,zipfile
from pathlib import Path
src=Path(__file__).resolve().parent
root=src.parent
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def package(art,w,dest):
    archive=dest/'bracer02.zip'
    data={'horn.npz':w/'base/source/horn.npz','pattern.json':art/'source/pattern.json','straps.json':art/'seat/straps.json'}
    data['plain.json']=art/'seat/plain.json'
    items={}
    for key in ['seat','crest']:
        for p in (art/key).rglob('*'):
            if p.suffix in ('.glb','.sculta') or p.name in ('recipe.json','plain.json','straps.json'):items[p.relative_to(art).as_posix()]=sha(p)
    assert len(items)==24
    lock=dict(inputs={n:sha(f) for n,f in data.items()},outputs=items)
    deps=['rig01/glb.py','hammer01/forge.py','hammer01/audit_mesh.py','hammer01/finish/finish.py',
          'bracer01/finish.py','gearparts01/parts.py','gearparts01/leaves.json']
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(src.iterdir()):
            if p.is_file() and p.suffix in {'.py','.md','.html','.js','.gd','.godot','.ps1','.cjs'}:
                z.write(p,'bracer02/'+p.name)
        for k in deps:z.write(root/k,k)
        for k,p in data.items():z.write(p,'data/'+k)
        z.writestr('data/rebuild.json',json.dumps(lock,indent=2))
    print('BR_PACK',archive.name,archive.stat().st_size,len(items))
if __name__=='__main__':package(*map(Path,sys.argv[1:4]))
