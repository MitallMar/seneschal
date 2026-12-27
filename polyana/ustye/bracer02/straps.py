"""Offline measurement and low-dimensional controls for the two straps.
The frame and tongue share exactly one translation. Tabs, rivets and shell stay fixed.
"""
from pathlib import Path
import numpy as np,sys,json,time
sys.path.insert(0,str(Path(__file__).parent))
from arm import parts,params,Body,TAGS,read,save
PITCH=11.
COUNT=4
ORDER=['Near_A','Near_Buckle','Near_Return','Near_Bend','Far_A','Far_Buckle','Far_Return','Far_Bend']
def belt(key):
    for kind in ('Wrap_belt','Hide_tail','Wrap_keeper','Bronze_ring','Iron_axis','Iron_bar','Iron_hole'):
        if key.startswith(kind):return int(key[len(kind)])
    return -1
def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3.-2*t)
def modes(v,labels):
    """+1 unit pulls the local piece inward by up to 1 mm."""
    a,r,z=params(v);a=a%360.
    # Four smooth weights in arc coordinates. The actual hole through the
    # buckle is rigid, so its neighbouring leather translates in the same frame.
    a0=smooth((a-70)/25)
    ab=smooth((a-95)/21)
    bc=smooth((a-144)/46)
    cd=smooth((a-190)/59)
    back=1.-smooth((a-252)/36)
    blend=np.stack([a0-ab,ab-bc,bc-cd,cd*back],axis=1)
    u=1.-np.abs(np.minimum(ab,1.-bc)-1.)
    radial=np.deg2rad(a+u*(128-a))
    direction=np.stack([-np.sin(radial),np.cos(radial),np.zeros_like(radial)],1)
    index=np.asarray([belt(n) for n in labels])
    fixed=np.asarray([n.startswith(('Bronze_ring','Iron_axis','Iron_bar')) for n in labels])
    blend[fixed]=[0.,1.,0.,0.]
    direction[fixed]=[-np.sin(np.deg2rad(128.)),np.cos(np.deg2rad(128.)),0]
    return np.concatenate([blend*(index==i)[:,None] for i in [0,1]],axis=1)[:,:,None]*direction[:,None,:]
def pieces(path):
    v=[];names=[];indices=[];zones=[];n=0
    for k,p,f in parts(path):
        pts,ids=np.unique(p,axis=0,return_inverse=True)
        v.append(pts);names.extend([k]*len(pts))
        indices.append(ids.ravel()[f]+n)
        zones.extend([k]*len(f));n+=len(pts)
    return np.concatenate(v),np.concatenate(indices),np.array(names),np.array(zones)
def underside(v,f,names):
    ids=np.flatnonzero([t.startswith('Wrap_belt') for t in names])
    tris=v[f[ids]]
    normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    ctr=tris.mean(1)
    g=(normals[:,:2]*ctr[:,:2]).sum(1)/np.maximum(1e-10,np.linalg.norm(ctr[:,:2],axis=1)*np.linalg.norm(normals,axis=1))
    # Verify the inward side by comparing the paired vertices at fixed angle.
    return ids[g<-.5]
def capture(folder,dest,use_cage=True):
    if use_cage:from cage import Lattice
    from mathutils.bvhtree import BVHTree as Tree
    t=time.perf_counter()
    b=Body(folder/'base/orc_m')
    sample=[];mode=[]
    for lod in ('','_lod'):
        v,f,labels,zones=pieces(folder/('seat/raw'+lod+'.glb'))
        control=modes(v,labels)
        tri=f[underside(v,f,zones)]
        vertices=np.unique(tri.ravel())
        edges=np.unique(np.sort(np.stack([tri,np.roll(tri,1,1)],2).reshape(-1,2),1),axis=0)
        sample.extend([v[vertices],v[tri].mean(1),v[edges].mean(1)])
        mode.extend([control[vertices],control[tri].mean(1),control[edges].mean(1)])
    points=np.vstack(sample)
    weights=np.vstack(mode)
    index=np.max(np.linalg.norm(weights,axis=-1),axis=1)>.0001
    points=points[index];weights=weights[index]
    if use_cage:cages={s:Lattice(b,s,points,PITCH) for s in TAGS}
    data=[];frames=[];gaps=[]
    for clip,frame,m in b.poses():
        p=b.skin(m)
        for tag in TAGS:
            arm=b.local(tag,p,m)
            sel=b.f
            for dim,rmin,rmax in [(2,-5.,250.),(1,-150.,170.),(0,-180.,180.)]:
                q=arm[sel,dim];sel=sel[(q.max(1)>=rmin)&(q.min(1)<=rmax)]
            ix,fi=np.unique(sel.ravel(),return_inverse=True)
            tree=Tree.FromPolygons(arm[ix].tolist(),fi.reshape(-1,3).tolist(),all_triangles=True)
            d=np.array([tree.find_nearest(t)[3] for t in points])
            if use_cage:data.append(cages[tag].sample(arm,m)-points)
            frames.append((clip,frame,tag));gaps.append(d)
    np.savez(dest/'support.npz',p=points,controls=weights,lattice=np.array(data),gaps=np.array(gaps))
    save(dest/'times.json',frames)
    print('BR_BELT',points.shape,len(frames),'guided' if use_cage else 'plain',np.percentile(gaps,[0,10,50,95,100]).round(2).tolist(),round(time.perf_counter()-t,2))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    capture(*map(Path,args[:2]),use_cage='--plain' not in args[2:])
