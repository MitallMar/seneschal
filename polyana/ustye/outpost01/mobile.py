"""One-file WebGL stream: object-local fixed point, per-corner projection, instanced blocks.
The high-resolution Blender and GLB deliveries never read this mobile derivative."""
import sys,json,hashlib
import numpy as np
from pathlib import Path
from finish import projection,tint,palette
from wear import normals,norm
from look import *
R,W=map(Path,sys.argv[1:3])
sys.path.insert(0,str(W/'deps'))
import fast_simplification as fs
out=W/'build'
store=open(out/'surface.bin','wb')
items=[]
def mobilemesh(group,k,a,f,uv,colors,n0,axis=True,code=None):
    f=f.astype('i')
    # Split the few vertices that lie between two different dominant-axis UV charts.
    uv=uv.reshape(-1,2).round(5)
    uvbase=uv.min(0);uvrange=np.maximum(.00001,np.ptp(uv,axis=0))
    scale=65535.
    ui=np.rint((uv-uvbase)*scale/uvrange).clip(0,65535).astype('<u2')
    sig=(f.ravel().astype('<u8')<<32)+(ui[:,0].astype('<u8')<<16)+ui[:,1]
    _,keep,inv=np.unique(sig,return_index=True,return_inverse=True)
    tag=f.ravel()[keep];idx=inv.reshape(-1,3).astype('<u4')
    p=a[tag];c=colors[tag];n=n0[tag]
    uv16=ui[keep]
    lo=p.min(0);ran=np.maximum(.00001,np.ptp(p,axis=0))
    xyz=np.rint((p-lo)*scale/ran).clip(0,65535).astype('<u2')
    b=np.zeros((len(p),16),dtype='uint8')
    b[:,:6]=xyz.view('u1').reshape(-1,6)
    b[:,6:10]=uv16.view('u1').reshape(-1,4)
    b[:,10:13]=np.clip(np.round(n*127+127),0,254).astype('u1')
    b[:,13:16]=np.rint(np.sqrt(c.clip(0,1))*255).astype('u1')
    items.append(dict(g=str(group),k=str(k),tag=code,lo=lo.tolist()+uvbase.tolist(),d=ran.tolist()+uvrange.tolist(),
                      v=len(p),f=idx.size,at=store.tell()))
    store.write(b.tobytes());store.write(idx.tobytes())
def make():
    d=np.load(out/'lite.npz')
    uvshade={}
    for i,(g,k) in enumerate(d['keys']):
        if g.endswith('/ Kit') or g[:2] in ('22','15'):continue
        p,f,v,ids,ao,vis=[d[q+str(i)] for q in 'vfc ias'.replace(' ','')]
        # Incidental material is simplified only in the handheld copy.
        if g[:2] in ('10','23','24') and len(f)>4000:
            from scipy.spatial import cKDTree
            a,ff=fs.simplify(p,f,target_count=int(len(f)*.49))
            sel=cKDTree(p).query(a)[1]
            p=a.astype('f');f=ff.astype('i')
            v,ids,ao,vis=[x[sel] for x in (v,ids,ao,vis)]
        n,weighted=normals(p,f)
        n=norm(n*.27+weighted*.73)
        uv=projection(k,p,f,ids)
        c=tint(k,p,v,ids)
        if g[:2] not in ('93','94'):
            c*=np.clip(.416+.58*ao+.38*vis,.38,1.29)[:,None]
        mobilemesh(g,k,p,f,uv,c,n)
    # The mobile layout reuses one surface per Q number, with a much lighter mesh.
    blocks=np.load(R/'Kit/Blocks.npz')
    refs=json.loads((R/'Kit/Blocks.json').read_text())
    positions=json.loads((R/'Kit/Placement.json').read_text())
    for key,meta in refs.items():
        p=blocks[key+'v'];f=blocks[key+'f']
        p,f=fs.simplify(p,f,target_count=222,agg=5)
        p=p.astype('f');f=f.astype('i')
        ids=np.full(len(p),meta['n'])
        uv=projection('ash',p,f,ids)
        n,weighted=normals(p,f);n=norm(n*.26+weighted*.74)
        tri=p[f];fn=norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
        j=np.argmax(abs(fn),axis=1)
        side=2*j+(fn[np.arange(len(fn)),j]<0)
        uv[:,:,0]+=(side[:,None]*.419753)%1
        uv[:,:,1]+=(side[:,None]*.67156)%1
        c=tint('ash',p,.818+.246*(ids*.618%1),ids)
        mobilemesh('K','ash',p,f,uv,c,n,True,key)
    idx={}
    groups={str(g)+str(k):i for i,(g,k) in enumerate(d['keys'])}
    for i,(g,k) in enumerate(d['keys']):
        if g.endswith('/ Kit'):
            ids=d['i'+str(i)]
            ao=d['a'+str(i)];vis=d['s'+str(i)]
            exposure=.42+.59*ao+.36*vis
            uvshade[str(g)+str(k)]=np.bincount(ids,weights=exposure)/np.maximum(1,np.bincount(ids))
    placements={}
    for row in positions:
        name=row['group']+' / Kit'+row['stone']
        ix=idx.get(name,0);idx[name]=ix+1
        val=uvshade[name][ix]
        mat=np.array(row['linear']);translation=np.array(row['xyz'])
        tr=np.c_[mat,translation].reshape(-1).round(5).tolist()
        tone=([2.31,1.96,1.55] if row['stone']=='band' else [1.,1.,1.])
        placements.setdefault(row['key'],[]).append(tr+(val*np.asarray(tone)).round(3).tolist())
    actors=[[x,h(y),-y,pi+a] for x,y,a in party]
    (out/'surface.json').write_text(json.dumps(dict(items=items,instances=placements,palette=palette,actors=actors),separators=(',',':')))
    print(len(items),store.tell(),sum(q['f']//3*len(placements.get(q['tag'],[0])) for q in items))
    store.close()
if __name__=='__main__':make()
