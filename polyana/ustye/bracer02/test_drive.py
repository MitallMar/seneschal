"""Independent check of the actual corrective position deltas and their contacts.
Run with --background Blender. All distances in millimetres.
"""
import sys,time,json
import numpy as np
from pathlib import Path
from mathutils.kdtree import KDTree
sys.path.insert(0,str(Path(__file__).parent))
from arm import Glb,Body,TAGS,read,save
from glb import YUP
from straps import pieces,belt,underside,ORDER
from screen import tree
def geometry(item,lod):
    g=Glb(item/'drive'/('steel'+lod+'.glb'))
    v,f=g.mesh()
    mesh=g.j['meshes'][0];extras=mesh['extras']
    assert extras['targetNames']==ORDER
    deltas=np.stack([g.arr(d['POSITION'])@YUP.T*1000/extras['millimetresPerUnit']
        for d in mesh['primitives'][0]['targets']])
    raw,faces,labels,zones=pieces(item/('raw'+lod+'.glb'))
    lookup=KDTree(len(raw))
    for j,p in enumerate(raw):lookup.insert(p,j)
    lookup.balance()
    mapping=np.array([lookup.find(p)[1] for p in v])
    assert np.abs(v-raw[mapping]).max()<.0001
    assert np.all(labels[mapping[f[:,0]]]==labels[mapping[f[:,1]]])
    ids=np.asarray([belt(k) for k in labels])[mapping]
    assert np.abs(deltas[:,ids==-1]).max()==0.
    by_tag=labels[mapping]
    for code in ('Bronze_ring','Iron_bar','Iron_axis'):
        for i in [0,1]:
            sel=(by_tag==code+str(i))
            assert sel.any()
            assert np.ptp(deltas[:,sel],axis=1).max()<.000001
    moving=np.flatnonzero(ids>=0)
    # Merge split UVs for collision tests on the same part only.
    ix,remap=np.unique(mapping[moving],return_inverse=True)
    rep={n:j for j,n in enumerate(mapping) if ids[j]>=0}
    take=np.array([rep[n] for n in ix])
    reindex=np.zeros(len(v),int)
    reindex[moving]=remap.ravel()
    f2=f[ids[f[:,0]]>=0];tri=reindex[f2]
    labs=by_tag[f2[:,0]]
    pts=v[take];d=deltas[:,take]
    underside_faces=tri[underside(pts,tri,labs)]
    ue=np.unique(np.sort(np.stack([tri,np.roll(tri,1,1)],2).reshape(-1,2),1),axis=0)
    length=np.linalg.norm(pts[ue[:,1]]-pts[ue[:,0]],axis=1)
    groups=[set(f) for f in tri]
    locked=np.flatnonzero(ids==-1)
    print('BR_MATCH',lod,len(take),len(tri),len(underside_faces),len(locked),flush=True)
    return pts,tri,labs,underside_faces,d,ue,length,groups
def run(base,item,weights,out,rate,step):
    start=time.perf_counter()
    b=Body(base);timeline=read(weights)
    assert timeline['names']==ORDER and timeline['hz']==60
    result={}
    for lod in ['','_lod']:
        v,f,labs,inner,D,e,length,groups=geometry(item,lod)
        data=[];loss=[];errors=[];challenge=[]
        for clip,frame,m in b.poses(rate,skip=step):
            if step>1 and clip=='Walk' and frame>40:continue
            world=b.skin(m)
            for tag in TAGS:
                flat=timeline['clips'][clip][tag];i=int(frame)
                w=np.array(flat[i])*(1.-frame+i)+(frame-i)*np.array(flat[min(i+1,len(flat)-1)])
                assert 0<=w.min()<=w.max()<=8.
                p=v+np.einsum('k,kij->ij',w,D)
                s=b.local(tag,world,m)
                sel=b.f
                for k,lo,hi in [(2,-12,235),(1,-160,155),(0,-170,170)]:
                    a=s[sel,k]
                    sel=sel[(a.max(1)>=lo)&(a.min(1)<=hi)]
                ix,u=np.unique(sel.ravel(),return_inverse=True)
                body=tree(s[ix],u.reshape(-1,3))
                bands=tree(p,f)
                hits=body.overlap(bands)
                if clip=='Bend' and frame==0:
                    challenge.append(len(tree(s[ix]+[0,-13.,0],u.reshape(-1,3)).overlap(bands)))
                stretch=np.abs(np.linalg.norm(p[e[:,1]]-p[e[:,0]],axis=1)/length-1.)
                if hits:errors.append([clip,frame,tag,len(hits),sorted(set(str(labs[y]) for x,y in hits))])
                # Each strap must still join the folded end, frame and keeper.
                if frame%1==0:
                    pairs=set()
                    for ia,ib in bands.overlap(bands):
                        if ia>=ib or not groups[ia].isdisjoint(groups[ib]):continue
                        if labs[ia]==labs[ib]:
                            loss.append([clip,frame,tag,'self',str(labs[ia])]);break
                        pairs.add((labs[ia],labs[ib]));pairs.add((labs[ib],labs[ia]))
                    for a1,b1 in [('Wrap_belt','Hide_tail'),('Wrap_belt','Iron_axis'),('Iron_bar','Bronze_ring'),('Bronze_ring','Iron_axis'),('Hide_tail','Wrap_keeper')]:
                        for j in ('0','1'):
                            if (a1+j,b1+j) not in pairs:loss.append([clip,frame,tag,a1+j,b1+j])
                row=[clip,frame,tag,round(float(stretch.max()),6)]
                for pts in [v,p]:
                    gap=np.array([body.find_nearest(t)[3] for t in pts[inner].mean(1)])
                    row.extend(np.percentile(gap,[0,50,95,100]).round(4).tolist())
                data.append(row)
        assert not challenge or min(challenge)>0
        vals=np.array([row[3:] for row in data])
        result[lod or 'full']=dict(rows=data,hits=errors,loose=loss,challenge=challenge)
        print('BR_DRIVE',lod,len(data),'hit',len(errors),errors[:2],'loose',len(loss),loss[:2],
            'median',np.median(vals,0).round(2).tolist(),'min',np.min(vals,0).round(2).tolist(),
            'max',np.max(vals,0).round(2).tolist(),round(time.perf_counter()-start,2),flush=True)
    save(out,dict(rate=rate,skip=step,results=result))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(*map(Path,args[:4]),int(args[4]),int(args[5]))
