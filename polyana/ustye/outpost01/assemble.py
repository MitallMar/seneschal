"""Aggregate stone pieces without fusing islands. Keep masonry groups editable."""
from drip import *
from pilgrims import party_props
from traces import evidence,vein,dust
from dome import dome,bank
from imperial import gatework,border
from faults import plates,dress,landings
import time,os
def save():
    out=W/'build'
    data={};keys=[];tris=0
    for (g,k),parts in sorted(site.by.items()):
        offset=0;verts=[];faces=[];val=[];obj=[]
        for i,(p,f,t) in enumerate(parts):
            verts.append(p);faces.append(f+offset);offset+=len(p)
            val.extend([t]*len(p));obj.extend([i]*len(p))
        a=np.concatenate(verts);f=simple(a,np.concatenate(faces))
        if not len(f):continue
        d=str(len(keys));keys.append([g,k])
        data['v'+d]=a;data['f'+d]=f
        data['c'+d]=np.asarray(val,dtype='f')
        data['i'+d]=np.asarray(obj,dtype='i')
        tris+=len(f)
        assert np.isfinite(a).all() and f.min()>=0 and f.max()<len(a)
    data['keys']=np.array(keys)
    np.savez(out/'raw.npz',**data)
    print('scene',len(keys),'batches',tris,'triangles',flush=True)
if __name__=='__main__':
    rand.seed(seed)
    roadwork();tower();east();gate();crypt()
    geology()
    dress(site.by)
    plates(shard,scree)
    landings()
    fall()
    gatework()
    border()
    evidence()
    vein()
    bank()
    site.compile()
    dislocate(rack)
    rack.report()
    age()
    grit()
    dust()
    settle()
    mineral()
    dome()
    party_props()
    save()
