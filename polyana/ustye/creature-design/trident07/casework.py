"""Build the two cover openings on the approved mirrored body, with its original UVs."""
from pathlib import Path
import numpy as np
import sys,hashlib
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'trident04'))
import shell
from shell import mf,check
from mesh import geometry
import igl
from igl.copyleft.cgal import remesh_self_intersections

PIN='7d278d4fb93e836bf1bed94f4c4c2b6a0abf6dbcfb8ac0a0fd17edac4899cfdf'
def normal(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-14)

def fade(x,lo,hi):
    s=np.clip((x-lo)/(hi-lo),0.,1.)
    return s*s*(3.-2*s)

def elongate(z):
    return z-60*fade(z,15.,-220.)

def read(source):
    assert hashlib.sha256(source.read_bytes()).hexdigest()==PIN
    p,t,a,inv,f=geometry(source)
    x=a['POSITION'].astype(float)*1000
    data=np.column_stack([x,a['TEXCOORD_0'],a['NORMAL'],a['TANGENT'],a['COLOR_0'],np.ones(len(x))])
    first=np.unique(inv,return_index=True)[1]
    dup=np.flatnonzero(first[inv]!=np.arange(len(inv)))
    mesh=mf.Mesh64(np.ascontiguousarray(data),f.astype(np.uint64),dup.astype(np.uint64),first[inv[dup]].astype(np.uint64))
    return check(mf.Manifold(mesh))

def build(source):
    whole=read(source)
    half=check(whole.trim_by_plane((1.,0.,0.),0.))
    assert abs(whole.volume()-2*half.volume())<.2
    # Warp before booleans. Moving vertices of long thin kerf triangles afterwards
    # can reverse their order along the otherwise planar inside edge.
    def stretch(q):
        return np.column_stack([q[:,:2],elongate(q[:,2])])
    core=half.scale((.950,1.,.959)).translate((0.,-7.,-2.6)).warp_batch(stretch)
    half=check(half.warp_batch(stretch))
    cut=shell.cutter(0.).warp_batch(stretch)
    # A single opening keeps the welded ventral seam of Mirror untouched.
    deck=check(whole.warp_batch(stretch)-check(cut+cut.mirror((1.,0.,0.))))
    solid=check(half^shell.cutter(2.).warp_batch(stretch))
    cap=check(solid-core.set_properties(0,lambda *_: []))
    return check(deck.simplify(.003)),check(cap.simplify(.003))

def topology(x,t):
    e=t[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    a,c=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    components,_=igl.facet_components(t)
    return int(np.sum(c!=2)),int(components)

def intersections(x,t):
    return remesh_self_intersections(np.array(x,dtype=float,order='C'),np.array(t,dtype=np.int64,order='C'),detect_only=True,cutoff=500)[2]

def pack(model):
    m=model.to_mesh64()
    v=m.vert_properties.copy();f=m.tri_verts.astype(int)
    # Both cuts inherit the same maps from +X. The plane itself is a UV seam.
    x,y,z=v[:,:3].T
    # Mirror already contains the reflected directions and handedness.
    # Inverse transpose for shading normals and forward Jacobian for tangents.
    axis=np.linspace(-351,310,4096)
    u=np.clip((15-np.interp(z,elongate(axis),axis))/235,0,1)
    dz=1+360/235.*u*(1-u)
    v[:,7]/=dz
    v[:,10]*=dz
    # Positions were already elongated before separating the covers.
    # Keep glTF float32 coordinates for all downstream topology tests.
    v[:,:3]=(v[:,:3]/1000).astype('f').astype(float)*1000
    mask=v[:,-1]>.5
    assert np.all(mask[f][:,:1]==mask[f])
    v[mask,5:8]=normal(v[mask,5:8])
    nn=v[mask,5:8];tt=v[mask,8:11]
    v[mask,8:11]=normal(tt-nn*np.sum(tt*nn,axis=1)[:,None])
    v[mask,11]=np.sign(v[mask,11])
    return v,f

def stats(v,f):
    p,i=np.unique(v[:,:3],axis=0,return_inverse=True)
    t=i[f]
    print('shape',v.shape,len(p),len(f),'bounds',p.min(0).round(2),p.max(0).round(2),
        'outside',np.sum(v[:,-1]>.5),'topology',topology(p,t),flush=True)
    bad=intersections(p,t)
    print('self',len(bad),'sample',p[t[bad[:1]]].round(5),flush=True)
    assert not len(bad) and topology(p,t)==(0,1)

if __name__=='__main__':
    root=Path(sys.argv[1])
    deck,cap=build(root/'source/Mirror.glb')
    v,f=pack(deck);w,g=pack(cap)
    stats(v,f);stats(w,g)
    with (root/'source/Case.npz').open('xb') as fp:
        np.savez(fp,v=v,f=f,w=w,g=g)
