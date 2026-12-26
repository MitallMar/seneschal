"""Pin incoming material before opening Blender. Run in the research checkout."""
from pathlib import Path
import sys, json, shutil, hashlib, subprocess
root=Path(__file__).resolve().parents[1]
src=Path('C:/Polyana/Dolya/art')
snap=root.parent/'codex-skills/packages/character-experiment/scripts/snapshot.py'
items={'DI-0043@p2':'glb master','DI-0052@E37_model01':'glb lod master',
       'DI-0084@E11_model01':'glb lod','DI-0097@v02':'actor actor_lod',
       'DI-0001@v09':'glb albedo-2k orm-2k normal-2k'}
for f in range(104,107):items[f'DI-{f:04d}@v01']='glb lod'
def run(w):
    dest=w/'base'
    dest.mkdir(parents=True)
    ledger={}
    for addr,slots in items.items():
        name,rev=addr.split('@')
        card=json.loads((root/f'library/catalog/{name}.json').read_text(encoding='utf8'))
        version=next(v for v in card['versions'] if v['rev']==rev)
        for key in slots.split():
            f=next(f for f in version['files'] if f['slot']==key)
            ledger[addr+'/'+key]={k:f[k] for k in ('path','sha256')}
    for k in ['Hound01/30-surface/v05/M.blend']:
        ledger['M-cage']={'path':k,'sha256':hashlib.sha256((src/k).read_bytes()).hexdigest()}
    manifest=w/'base.json'
    def check(mode,p,*extra):subprocess.run([sys.executable,'-I','-B','-X','utf8',snap,mode,p,manifest,*extra],check=True)
    check('record',src,*[v['path'] for v in ledger.values()])
    frozen=json.loads(manifest.read_text('utf8'))['sha256']
    for v in ledger.values():
        k=v['path']
        if frozen[k]!=v['sha256']:raise ValueError(k)
        (dest/k).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(src/k,dest/k)
    check('copy',dest)
    (w/'incoming.json').write_text(json.dumps(ledger,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
if __name__=='__main__':run(Path(sys.argv[1]))
