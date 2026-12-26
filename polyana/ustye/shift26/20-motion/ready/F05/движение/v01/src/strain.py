"""Compare deformation against rest. Ratios for each moving patch, no UV seam duplication."""
import bpy,numpy as np,json
from pathlib import Path
src=Path(bpy.data.filepath);out=src.parent
mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.name==src.stem+'_Surface')
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
areas=json.loads((out/'atlas.json').read_text())
raw=mesh.data
raw.calc_loop_triangles()
tris=np.array([t.vertices[:] for t in raw.loop_triangles],dtype=np.int32)
face=np.array([t.polygon_index for t in raw.loop_triangles],dtype=np.int32)
def values(data):
    v=np.empty((len(data.vertices),3),dtype=np.float32)
    data.vertices.foreach_get('co',v.ravel())
    a,b,c=v[tris.T]
    edge=np.stack((b-a,c-a,c-b),axis=1)
    return np.linalg.norm(np.cross(b-a,c-a),axis=1),np.linalg.norm(edge,axis=2)
area0,edge0=values(raw)
outcome={}
for name,n in json.loads((out/'build.json').read_text())['clips'].items():
    rig.animation_data.action=bpy.data.actions[name]
    strains=[]
    changes=[]
    for fr in range(round(30*n)+1):
        bpy.context.scene.frame_set(1+fr)
        area,edge=values(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
        strains.append(area/area0);changes.append(edge/edge0)
    arr=np.array(strains);delta=np.array(changes)
    data={}
    for part in areas:
        label=part['label']
        ix=np.flatnonzero((face>=part['face']) & (face<part['face_end']))
        ratios=arr[:,ix]
        change=delta[:,ix]
        if np.max(abs(ratios-1))<.001:continue
        pos=np.unravel_index(ratios.argmin(),ratios.shape)
        hi=np.unravel_index(ratios.argmax(),ratios.shape)
        data[label]=dict(min_ratio=round(float(ratios.min()),4),min_frame=int(pos[0])+1,max_ratio=round(float(ratios.max()),4),max_frame=int(hi[0])+1,p95_strain=round(float(np.percentile(abs(change-1),95)),4))
    print(name,[(k,v['min_ratio'],v['max_ratio'],v['p95_strain']) for k,v in data.items()])
    outcome[name]=data
(out/'strain.json').write_text(json.dumps(outcome,indent=2))
