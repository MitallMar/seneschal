"""A small equipment-only clearance cue in the middle of Watch. Never rewrite a rig or an animation."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base02 import *

def correction(code,body):
    return -18 if code=='EQ49' and body=='human_f' else 0

def factor(f):
    t=max(0.,min(1.,(f-66)/24,(152-f)/20))
    return t*t*(3-2*t)

def active(batch,key):
    return any(correction(batch.items[key]['code'],b) for b in CODES)

def contacts(batch,name,r,size,bind,product):
    from process02 import FIT
    poses=[]
    for b in CODES:
        if bind[b]!=size:continue
        for tag,lod in [('detail',''),('lod','_lod')]:
            path='coat/steel'+lod+'.glb'
            poses.append(dict(file=str(product.at(path)),sha=product.hashes[path],mesh=product.result[tag]['surface'],
                              code=r['code'],body=b,lod=tag,actor=batch.actors[b][tag]['sha256'],step=.5,
                              delta=correction(r['code'],b)))
    def build(p):
        import subprocess
        save(p/'poses.json',poses)
        with (p/'worker.log').open('xb') as f:
            s=subprocess.run([BLENDER,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1',
                              '--python',HERE/'watch.py','--',p],stdout=f,stderr=subprocess.STDOUT,timeout=1400,creationflags=HIDDEN)
        require(not s.returncode,(p/'worker.log').read_text('utf8',errors='ignore')[-450:])
        data=read(p/'hold.json')
        require(len(data)==len(poses),'coverage loss')
        for d in data.values():
            for n,m in d['motions'].items():
                t=m['shields']['item']
                require(m['samples']==(321 if n=='Watch' else 241) and t['control'] and not t['crossings'],str(t)[:260])
        return dict(samples=len(poses)*562,contacts=0,controls=len(poses)*2)
    batch.proofs[name,size]=batch.store.run('clearance',name+'-'+size,dict(poses=[{k:v for k,v in x.items() if k not in ('sha','file')} for x in poses],
        cant=r['cant']),FIT+[HERE/'watch.py',HERE/'guardcheck.py'],build,[BLENDER])

if __name__=='__main__':
    from guardcheck import clear_hammer
    import numpy as np
    import wear
    class Trial(wear.Actor):
        def __init__(self,path):
            super().__init__(path)
            original=self.g.pose
            def posed(clip,times):
                result=original(clip,times)
                if clip=='Watch':
                    for t,m in zip(times,result):
                        clear_hammer(self.g,m,delta*factor(t*60))
                return result
            self.g.pose=posed
    wear.Actor=Trial
    root=Path(sys.argv[-1])
    out={}
    for row in read(root/'poses.json'):
        delta=row['delta']
        shield=wear.mounted(row['code'],Path(row['file']))
        require(shield.sha==row['sha'],'shield changed')
        report=wear.audit(row['body'],row['lod'],{'item':shield},.5,False)
        require(report['actor_sha']==row['actor'],'actor changed')
        out[row['body']+'/'+row['lod']]=report
    save(root/'hold.json',out)
