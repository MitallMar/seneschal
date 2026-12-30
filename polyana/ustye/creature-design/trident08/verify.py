"""Match the two lifted fold centre lines to the final browser evaluation."""
from pathlib import Path
import numpy as np
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fold import A,GLB,lifted,Rig,V
from compare import skin_subset

def verify(src,base,out):
    r=Rig(src/'source')
    g=GLB(base/'Trident07.glb')
    samples=json.loads((out/'TrialSample.json').read_text('utf8'))
    poses=A.frames(g,'Unfurl',np.array([s['f'] for s in samples])/60)
    er=[]
    for row,m in zip(samples,poses):
        side,f=row['side'],row['f']
        raw=(out/('form1'+side+'.bin')).read_bytes()
        n=r.fan.n*2
        xx=np.frombuffer(raw,'<f4',n*3).reshape(-1,3).astype(float)*1000
        js=np.frombuffer(raw,'<u2',n*4,n*24).reshape(-1,4)
        wt=np.frombuffer(raw,'<f4',n*4,n*32).reshape(-1,4).astype(float)
        pts=skin_subset(xx,js,wt,lifted(m,r,side,f))
        a=np.array(row['verts'])
        err=np.linalg.norm(pts[a[:,0].astype(int)]-a[:,1:]*1000,axis=1)
        er.extend(err.tolist())
    print('Browser point count',len(er),'max error mm',max(er))
    assert len(samples)==22 and max(er)<.001
    for name in ['lift','liftR']:
        d=json.loads((out/(name+'.json')).read_text('utf8'))['1']
        assert d['fault'][0]>0 and d['samples']==433 and d['results']=={}
    A.dump(out/'match.json',{'n':len(er),'maxMM':max(er)})
if __name__=='__main__':verify(*map(Path,sys.argv[1:4]))
