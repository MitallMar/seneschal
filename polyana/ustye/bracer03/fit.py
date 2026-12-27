"""Two-input E18 bench. Uses only verified copies. The rig landmark names are shared."""
from pathlib import Path
import sys,subprocess,json,time,hashlib,zipfile,shutil,argparse,re
src=Path(__file__).resolve().parent
root=src.parent
sys.path.insert(0,str(root/'bracer02'))
from arm import read,save,sha
ART=Path('C:/Polyana/Dolya/art')
BL='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
def selection(key,default):
    ref,_,rev=key.partition('@')
    if not re.fullmatch('DI-[0-9]{4,8}',ref):raise ValueError(key)
    card=read(root/'library/catalog'/(ref+'.json'))
    v=next(v for v in card['versions'] if v['rev']==(rev or default))
    return ref+'@'+v['rev'],{x['slot']:x for x in v['files']}
def invoke(folder,name,script,args,marker):
    log=folder/(name+'.log')
    cmd=[BL,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',str(script),'--',*map(str,args)]
    with log.open('wb') as out:
        p=subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT)
    if p.returncode or marker not in log.read_text('utf8',errors='replace'):raise RuntimeError(str(log))
def scan(item,who,d):
    code,kit=selection(item,'fit02')
    ref,actor=selection(who,'rig01')
    if code!='DI-0107@fit02' or not ref.endswith('@rig01'):raise ValueError('unsupported recipe or rig')
    d.mkdir(exist_ok=False,parents=True)
    metadata={'item':code,'profile':ref,'inputs':{}}
    def take(files,k,to):
        v=files[k];p=ART/v['path']
        if sha(p)!=v['sha256']:raise ValueError(k)
        to.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(p,to)
        assert not to.samefile(p) and sha(to)==v['sha256']
        metadata['inputs'][k]=dict(path=v['path'],sha=v['sha256'])
    for k,name in [('glb','body.glb'),('bind','bind.json')]:take(actor,k,d/'base'/name)
    take(kit,'code',d/'source.zip')
    with zipfile.ZipFile(d/'source.zip') as ar:
        for name in ['horn.npz','pattern.json']:(d/name).write_bytes(ar.read('data/'+name))
    metadata['body']=read(d/'base/bind.json')['body']
    save(d/'inputs.json',metadata)
    invoke(d,'scan',src/'scan.py',[d/'base',d],'BR_SURVEY')
    print('SCAN',ref,metadata['body'],flush=True)
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('item');a.add_argument('person')
    a.add_argument('--out',type=Path);a.add_argument('--phase',choices=['all','scan','make','test'],default='all')
    o=a.parse_args()
    d=o.out or Path('C:/Polyana/_work/Ustye/Bracer03')/(o.person+'-'+str(time.time_ns()))
    if o.phase in ('all','scan'):scan(o.item,o.person,d)
    row=read(d/'inputs.json')
    assert row['item']==selection(o.item,'fit02')[0] and row['profile']==selection(o.person,'rig01')[0]
    if o.phase!='scan':
        from recipe import make
        make(d,row,o.phase)
if __name__=='__main__':main()
