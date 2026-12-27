"""MikkTSpace, break-line and occlusion fields, from the actual game normals."""
from pathlib import Path
import bpy,sys,math
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from studio import *

def compute(root):
    meta=read(root/'parts.json')
    with np.load(root/'cage.npz') as data:m=dict(data)
    obj=mesh_object(root.name,None,meta,m)
    me=obj.data
    me.calc_tangents(uvmap='Atlas')
    def prop(x,name,n):
        out=np.empty(len(x)*n,np.float32)
        x.foreach_get(name,out)
        return out.reshape(-1,3,n)
    tangent=prop(me.loops,'tangent',3)
    sign=prop(me.loops,'bitangent_sign',1)
    normals=prop(me.corner_normals,'vector',3)
    assert np.min((normals*m['n']).sum(-1))>.9998
    assert np.max(abs(norm(tangent)-1))<.0001
    assert np.all(np.abs(sign)==1)
    assert np.max(abs((normals*tangent).sum(-1)))<.0002
    # Positive bend (convex), negative (inside corners) with the opposite-vertex convention.
    v,f=m['v'],m['f']
    face=unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))
    edges={}
    bends=np.zeros(f.shape)
    height=np.zeros(f.shape)
    for i,tri in enumerate(f):
        for j in range(3):
            a,b=tri[(j+1)%3],tri[(j+2)%3]
            if (b,a) in edges:
                k,l=edges.pop((b,a))
                angle=np.arccos(np.clip(face[k]@face[i],-1,1))
                if (v[tri[j]]-v[a])@face[k]>0:angle=-angle
                bends[i,j]=bends[k,l]=angle
            else:edges[(a,b)]=(i,j)
    assert not edges
    for j in range(3):
        v0=v[f[:,(j+1)%3]]
        height[:,j]=norm(np.cross(v[f[:,j]]-v0,unit(v[f[:,(j+2)%3]]-v0)))
    # Proximity shadows in rest only. Limit distance so moving limbs do not stamp silhouettes.
    tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    rays=160
    d=np.arange(rays)
    z=(d+.5)*2/rays-1
    q=d*2.39996323
    r=np.sqrt(1-z*z)
    dirs=np.column_stack([np.cos(q)*r,np.sin(q)*r,z])
    vectors=[Vector(x) for x in dirs]
    ao=np.zeros(len(v))
    for j,(p,n) in enumerate(zip(v,m['avg'])):
        at=Vector(p+n*.31)
        dots=dirs@n
        total=0.
        for i in np.flatnonzero(dots>0):
            hit=tree.ray_cast(at,vectors[i],95.)
            if hit[0]!=None:total+=dots[i]*(1.-hit[3]/95.)**1.35
        ao[j]=total/dots.clip(0).sum()
    print(root.name,'bake basis',len(v),len(f),np.quantile(ao,[.1,.5,.9]),flush=True)
    np.savez(root/'basis.npz',n=normals,t=tangent,sign=sign,ao=ao,bends=bends,height=height)

for path in sys.argv[sys.argv.index('--')+1:]:
    compute(Path(path))
