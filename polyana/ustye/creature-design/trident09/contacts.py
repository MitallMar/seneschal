"""Exact surface gaps at the sampled keys. Tighten the search bound after each improvement."""
import sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident07'))
from measure import solid
import audit as A

def check(folder):
    g,b,data=A.parts(folder)
    out={}
    tags=['Cover.L','Cover.R','Membrane.L','Membrane.R']
    fixed={name:solid(data[name][0],data[name][1]) for name in tags[:2]}
    pairs=[('Cover.L','Cover.R')]+[('Body',key) for key in tags]+[('Cover'+side,'Membrane'+side) for side in ['.L','.R']]
    start=time.monotonic()
    for name in ['Unfurl','Guard']:
        indices=np.arange(b['clips'][name]+1)
        for i,m in zip(indices,A.frames(g,name,indices/60.)):
            surfaces={}
            for key in ['Body',*tags]:
                x,f,j,w=data[key]
                if key in fixed:
                    assert j[:,0].min()==j[:,0].max() and np.min(w[:,0])==1
                    surfaces[key]=fixed[key].transform(m[j[0,0],:3])
                else:
                    surfaces[key]=solid(A.locate(data[key],m),f)
            for x,y in pairs:
                key=x+'/'+y
                best=out.get(key,[24.])[0]
                gap=surfaces[x].min_gap(surfaces[y],best+.001)
                if gap<best:out[key]=[float(gap),name,int(i)]
                assert gap>.05,(gap,name,i,key)
            if i%60==0:print(name,i,'seconds',round(time.monotonic()-start,1),flush=True)
    assert len(out)==len(pairs)
    A.dump(folder/'gaps1.json',dict(sha=b['sha'],step=1,pairs=out))
    print(out)
if __name__=='__main__':check(Path(sys.argv[1]))
