"""Shelf of editable masters for the preview. No writes in DI or the game."""
from forge import work,finish
from roots import *
import subprocess,json
CHECK=Path('C:/Polyana/Tools/Seneschal/blend_paths.py')
def master(d,src):
    ret={}
    for code in CARD['fittings']:
        dest=d/(code+'.blend')
        log=d/(code+'.log')
        cmd=[BLENDER,'--background','-t','2','--factory-startup','--disable-autoexec']
        script=['--python-exit-code','1','--python',D/'master.py']
        with log.open('xb') as f:
            for args in [cmd+script+['--',src/code,dest],cmd+[dest,'--python-exit-code','1','--python',CHECK]+script+['--','check']]:
                p=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,timeout=270,creationflags=HIDDEN)
                f.flush()
                require(not p.returncode,log.read_text('utf8',errors='ignore')[-650:])
        text=log.read_text('utf8',errors='ignore')
        info=json.loads(next(l.split('SENESCHAL_PATHS ')[1] for l in text.splitlines() if 'SENESCHAL_PATHS ' in l))
        require(text.count('MASTER_OK')==2 and info['total']==0 and not info['missing'] and not info['manual'],'external paths')
        ret[code]=sha(dest)
    return ret
def masters(store,stages):
    src=stages['stand']
    stages['masters']=store.run('masters','03',{k:v for k,v in src.hashes.items() if k.endswith(('twin.glb','grip.glb','panel.glb'))},
        [D/'edition.py',D/'master.py'],lambda d:master(d,src.path/'assets'),[BLENDER,CHECK])
if __name__=='__main__':
    store=Store(WORK/'store')
    stages=work(store,'stand')
    masters(store,stages)
    finish(store,stages)
