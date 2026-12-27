"""Select trusted library inputs for a new bench outside art. Never open originals in Blender."""
import hashlib,json,sys,shutil,subprocess,zipfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]
art=Path('C:/Polyana/Dolya/art/Rig01')
snap=src.parent/'codex-skills/packages/character-experiment/scripts/snapshot.py'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(w):
    dest=w/'base'
    dest.mkdir(parents=True)
    records={}
    def take(card,version,slots):
        c=json.loads((src/'library/catalog'/f'{card}.json').read_text('utf8'))
        v=next(v for v in c['versions'] if v['rev']==version)
        for k in slots.split():
            f=next(f for f in v['files'] if f['slot']==k)
            path=Path(f['path']).relative_to('Rig01').as_posix()
            assert digest(art/path)==f['sha256']
            records[path]=dict(id=card+'@'+version+'/'+k,sha256=f['sha256'])
    for n in ('0044','0045'):take('DI-'+n,'rig01','glb bind')
    take('DI-0107','pilot01','code '+' '.join(key+'_'+slot for key in ('orc_m','human_f') for slot in ('recipe','glb','lod','sculta','sculta_lod')))
    for key in ('orc_m','human_f'):
        r=json.loads((art/key/'recipe.json').read_text('utf8'))
        assert r['profile']['incoming']==records[key+'/body.glb']['sha256']
        for k in ('raw','raw_lod'):
            n=key+'/'+k+'.glb'
            assert digest(art/n)==r['checks'][k]['glb']
            records[n]=dict(id=key+'_recipe/checks/'+k,sha256=r['checks'][k]['glb'])
    with zipfile.ZipFile(art/'source/pilot.zip') as archive:
        n='source/horn.npz'
        assert (art/n).read_bytes()==archive.read('trophy02/horn.npz')
        records[n]=dict(id='DI-0107@pilot01/code/trophy02/horn.npz',sha256=digest(art/n))
    def inventory(task,path,*args):
        subprocess.run([sys.executable,'-I','-B','-X','utf8',snap,task,path,w/'base.json',*args],check=True)
    inventory('record',art,*records)
    for k,item in records.items():
        (dest/k).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(art/k,dest/k)
        assert digest(dest/k)==item['sha256']
    inventory('copy',dest)
    (w/'incoming.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':run(Path(sys.argv[1]))
