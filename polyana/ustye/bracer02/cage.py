"""Offline comparison with a triangle-bound sparse lattice, inspired by Humanoit.
https://github.com/azakhary/humanoit/blob/36021fae83065b0112b2a4b4ccc165bb79826857/src/clothing/tailored-bind.js
Independently implemented for local mirrored wrist frames. Neither model indices
nor weights cross between people. This module is a diagnostic only.
"""
import sys,time,itertools,collections
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree as Tree
sys.path.insert(0,str(Path(__file__).parent))
from arm import Body,TAGS,parts,save,params
class Lattice:
    def __init__(self,b,tag,v,mm=22.):
        self.b=b;self.tag=tag;self.rest=v
        # For each occupied cell build its 8 trilinear contributions.
        lower=np.floor(v/mm).astype(int);fraction=v/mm-lower
        side=np.asarray(list(itertools.product([0,1],repeat=3)))
        nodes=lower[:,None,:]+side
        cell_ids,self.index=np.unique(nodes.reshape(-1,3),axis=0,return_inverse=True)
        self.index=self.index.reshape(-1,8)
        self.weight=np.prod(np.where(side,fraction[:,None,:],1-fraction[:,None,:]),2)
        assert np.allclose(self.weight.sum(1),1)
        self.nodes=nodes=cell_ids*mm
        # Use the connected arm, not a neighbouring torso or the other hand.
        ids,faces=b.limb(tag);f=ids[faces]
        skin=b.local(tag,b.v)
        ref=Tree.FromPolygons(skin[ids].tolist(),faces.tolist(),all_triangles=True)
        near=[ref.find_nearest(pt) for pt in nodes]
        q=np.array([p[0] for p in near])
        self.tri=tri=f[[p[2] for p in near]]
        x,y,z=skin[tri].transpose(1,0,2)
        edges=np.stack([y-x,z-x],axis=1)
        uv=np.einsum('ijk,ik->ij',np.linalg.pinv(edges.transpose(0,2,1)),q-x)
        self.bary=np.c_[1-uv.sum(1),uv]
        assert self.bary.min()>-.004,self.bary.min()
        self.off=nodes-np.einsum('ij,ijk->ik',self.bary,skin[tri])
        # Dominant influence at the closest triangle corner.
        pick=tri[np.arange(len(tri)),self.bary.argmax(1)]
        self.parent=b.ids[pick,b.weights[pick].argmax(1)]
        m=b.frame(tag)
        self.axes=m[:3,:3]
        self.was=skin
    def corners(self,local,pose):
        r=self.b.frame(self.tag,pose)[:3,:3]
        twist=r.T@pose[self.parent,:3,:3]@self.axes
        return np.einsum('ij,ijk->ik',self.bary,local[self.tri])+np.einsum('ijk,ik->ij',twist,self.off)
    def apply(self,nodes):
        return np.einsum('ij,ijk->ik',self.weight,nodes[self.index])
    def sample(self,local,pose):return self.apply(self.corners(local,pose))
def gather(path):
    all_v=[];all_f=[];names=[];types=[];n=0;indices={}
    for name,p,f in parts(path):
        pts,ix=np.unique(p,axis=0,return_inverse=True);faces=ix.ravel()[f]
        assert np.isfinite(pts).all()
        group='brass' if name.startswith(('Bronze_ring','Iron_bar','Bronze_lock','Iron_axis')) else (
                'shell' if name.startswith('Horn') else 'leather' if name=='Hide_body' else 'detail')
        all_v.append(pts);all_f.append(faces+n);types.extend([group]*len(pts))
        names.extend([name]*len(faces))
        indices[name]=list(range(n,n+len(pts)))
        n+=len(pts)
    return np.concatenate(all_v),np.concatenate(all_f),np.array(names),np.array(types),indices
def measures(v,f,names,types,ids):
    # All triangles in each group share one material. Use correspondences in
    # the original triangulation, including edge lengths on the buckle perimeter.
    edges=np.unique(np.sort(np.stack([f,np.roll(f,1,1)],2).reshape(-1,2),1),axis=0)
    def length(x):return np.linalg.norm(x[:,0]-x[:,1],axis=1)
    lens=length(v[edges])
    edges=edges[lens>.75];lens=lens[lens>.75]
    spans={}
    for k,j in ids.items():
        if not k.startswith(('Bronze_ring','Horn')):continue
        axis=np.ptp(v[j],axis=0).argmax()
        if k.startswith('Bronze'):
            # Both buckles have their long upright edges parallel to +Z.
            axis=2
        a=np.array(j);pairs=a[np.array([v[j,axis].argmin(),v[j,axis].argmax()])]
        spans[k]=(pairs,np.linalg.norm(v[pairs[1]]-v[pairs[0]]))
    def calc(p):
        changes=np.abs(length(p[edges])/lens-1.)*100
        delta=np.linalg.norm(p-v,axis=1)
        r={'shift':float(delta.max())}
        for label in ('brass','shell','leather'):
            q=changes[types[edges[:,0]]==label]
            r[label]=float(q.max())
            r[label+'_95']=float(np.percentile(q,95))
        for k,(ab,d) in spans.items():r[k]=float(np.linalg.norm(p[ab[0]]-p[ab[1]])-d)
        return r
    return calc
def flex_mask(v,f,names):
    """Preserve plates and fittings. Let only unsupported leather and its binding follow."""
    movable=np.asarray([s in ['Hide_body','Edge_fold0','Edge_fold1','Wrap_side0','Wrap_side1',
           'Wrap_facing0','Wrap_facing1','Edge_piping0','Edge_piping1'] or s.startswith('Thread_') for s in names])
    support=Tree.FromPolygons(v.tolist(),f[~movable].tolist(),all_triangles=True)
    dist=np.array([support.find_nearest(t)[3] for t in v])
    u=np.clip((dist-4.)/28.,0.,1.)
    return (u*u*(3.-2*u))[:,None]
def limited(v,q,mask):
    delta=q-v
    return v+mask*.35*delta/(1+np.linalg.norm(delta,axis=1,keepdims=True)*.35/2.5)
def run(base,path,dest,skip,mm,mode):
    start=time.perf_counter()
    b=Body(base)
    v,f,names,types,ids=gather(path)
    f_list=f.tolist()
    calc=measures(v,f,names,types,ids)
    mask=flex_mask(v,f,names)
    survey=f[(names=='Hide_body')]
    centroids=v[survey].mean(1)
    normals=np.cross(v[survey[:,1]]-v[survey[:,0]],v[survey[:,2]]-v[survey[:,0]])
    cosine=(normals[:,:2]*centroids[:,:2]).sum(1)/np.maximum(1.e-10,np.linalg.norm(centroids[:,:2],axis=1)*np.linalg.norm(normals,axis=1))
    under=survey[(cosine<-.5)&(mask[survey].mean((1,2))>.15)]
    assert len(under)>5,len(under)
    cages={s:Lattice(b,s,v,mm) for s in TAGS}
    I=np.broadcast_to(np.eye(4),b.ibm.shape)
    report=dict(mode=mode,under=len(under),mesh=path.name,pitch=mm,cells={s:len(c.nodes) for s,c in cages.items()},ref={},
        markers={s:collections.Counter({k:int((c.parent==i).sum()) for k,i in b.g.names.items() if i in c.parent}) for s,c in cages.items()},frames=[])
    for s,c in cages.items():
        neutral=c.sample(c.was,I)
        report['ref'][s]=calc(neutral)
        assert np.max(abs(neutral-v))<.0005
    rigid=Tree.FromPolygons(v.tolist(),f_list,all_triangles=True)
    lo=v.min(0);hi=v.max(0)
    for clip,frame,m in b.poses():
        if skip>1 and frame%skip and clip!='Climb':continue
        p=b.skin(m)
        for tag in TAGS:
            arm=b.local(tag,p,m);c=cages[tag]
            q=c.sample(arm,m)
            if mode=='flex':q=limited(v,q,mask)
            mp=calc(q)
            # Compact the skin before rebuilding the BVHs.
            mn=np.minimum(lo,q.min(0))-.05;mx=np.maximum(hi,q.max(0))+.05
            sel=b.f
            if mode=='flex':mn-=80;mx+=80
            for j in (2,1,0):
                a=arm[sel,j]
                sel=sel[(a.min(1)<=mx[j])&(a.max(1)>=mn[j])]
            ix,fi=np.unique(sel.ravel(),return_inverse=True)
            tree=Tree.FromPolygons(arm[ix].tolist(),fi.reshape(-1,3).tolist(),all_triangles=True)
            if mode=='flex':
                for g,t in [('rigid',v),('soft',q)]:
                    gap=np.array([tree.find_nearest(pt)[3] for pt in t[under].mean(1)])
                    for key,u in zip(('min','median','p95','max'),np.percentile(gap,[0,50,95,100])):mp[g+'_'+key]=float(u)
            dynamic=Tree.FromPolygons(q.tolist(),f_list,all_triangles=True)
            contacts=tree.overlap(dynamic)
            counts=dict(collections.Counter(map(str,names[[j for _,j in contacts]])))
            both=[len(tree.overlap(rigid)),len(contacts)]
            report['frames'].append(dict(clip=clip,frame=frame,tag=tag,metrics=mp,hits=both,parts=counts))
    report['time']=round(time.perf_counter()-start,3)
    save(dest,report)
    worst={key:max(report['frames'],key=lambda x:abs(x['metrics'][key])) for key in report['frames'][0]['metrics']}
    print('BR_CAGE',len(report['frames']),report['cells'],report['time'],'s',
          'intersections',np.count_nonzero([r['hits'] for r in report['frames']],axis=0).tolist(),
          'worst',[(k,v['clip'],v['frame'],v['tag'],round(v['metrics'][k],2)) for k,v in worst.items()],flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    run(*map(Path,args[:3]),int(args[3]),float(args[4]),args[5] if len(args)>5 else 'full')
