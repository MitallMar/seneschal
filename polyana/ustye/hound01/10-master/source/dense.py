"""Independent high mesh health audit. Each closed component is evaluated in isolation."""
import bpy,numpy as np,sys,json
from mathutils.bvhtree import BVHTree
from pathlib import Path
out=Path(bpy.data.filepath).parent
def read(group,key,n=1,dt='i'):
    a=np.empty(len(group)*n,dtype=dt)
    group.foreach_get(key,a)
    return a.reshape(-1,n) if n>1 else a
errors=[]; islands=0; report={}
for o in bpy.context.scene.objects:
    if o.type!='MESH':continue
    me=o.data
    xyz=read(me.vertices,'co',3,'f')
    edges=read(me.edges,'vertices',2)
    counts=np.bincount(read(me.loops,'edge_index'),minlength=len(edges))
    assert np.all(counts==2),o.name
    assert np.isfinite(xyz).all() and xyz[:,2].min()>=-.00001,o.name
    assert 'GameAtlas' in me.uv_layers and 'UVMap' in me.uv_layers
    for layer in me.uv_layers:
        assert np.isfinite(read(layer.data,'uv',2,'f')).all()
    comp=np.arange(len(xyz),dtype='i')
    for _ in range(90):
        a,b=comp[edges.T]
        if np.array_equal(a,b):break
        np.minimum.at(comp,a,b);np.minimum.at(comp,b,a);comp=comp[comp]
    else: raise RuntimeError('connectivity')
    tri=read(me.loop_triangles,'vertices',3)
    part=comp[tri[:,0]]
    line=[]
    for cid in np.unique(part):
        ids=np.where(part==cid)[0]
        ids_v,remap=np.unique(tri[ids].ravel(),return_inverse=True)
        vv=xyz[ids_v]; faces=remap.reshape(-1,3)
        tree=BVHTree.FromPolygons(vv.tolist(),faces.tolist(),all_triangles=True)
        pairs=np.array(tree.overlap(tree),dtype='i').reshape(-1,2)
        pairs=pairs[pairs[:,0]<pairs[:,1]]
        count=0; example=None
        for start in range(0,len(pairs),80000):
            q=pairs[start:start+80000]
            a,b=faces[q.T]
            isolated=~(a[:,:,None]==b[:,None,:]).any(axis=(1,2))
            if np.any(isolated):
                count+=int(isolated.sum())
                example=[round(float(t),4) for t in np.mean(vv[a[isolated][0]],axis=0)]
        if count:errors.append((o.name,int(cid),count,example))
        islands+=1
        line.append([int(cid),len(ids),count])
    print(o.name,len(line),'components',sum(x[2] for x in line),'intersections',flush=True)
    report[o.name]=line
print('M2_DENSE',islands,'errors',errors,flush=True)
(out/'dense.json').write_text(json.dumps(dict(islands=islands,errors=errors,report=report),indent=1))


assert islands==110 and not errors, "Inspect dense.json"
