from pathlib import Path
import bpy,math,sys,json,time,struct
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
d=Path(sys.argv[-1]);start=time.monotonic()
with (d/'M6.glb').open('rb') as f:
    magic,rev,total,size,kind=struct.unpack('<4sIII4s',f.read(20));assert magic==b'glTF' and rev==2 and kind==b'JSON'
    j=json.loads(f.read(size))
    assert len(j['skins'][0]['joints'])==6
    tri=sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives'])
    assert all('COLOR_0' in p['attributes'] for m in j['meshes'] for p in m['primitives'])
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(d/'M6.glb'))
ob=bpy.data.objects['M6_Surface'];rig=bpy.data.objects['M6_Rig']
assert len(rig.data.bones)==6 and {a.name for a in bpy.data.actions}=={'M6_Wait','M6_Snap'}
m=ob.data;m.calc_loop_triangles()
assert len(m.loop_triangles)==tri
labels=np.zeros(len(m.vertices),np.int32)
for v in m.vertices:
    weights=[(ob.vertex_groups[t.group].name,t.weight) for t in v.groups if t.weight>.0001]
    assert len(weights)==1 and weights[0][1]>.9999
    labels[v.index]=0 if weights[0][0]=='M6_Root' else int(weights[0][0][-1])
faces=np.array([t.vertices[:] for t in m.loop_triangles],np.int32)
assert (labels[faces].min(1)==labels[faces].max(1)).all()
parts=[]
for i in range(6):
    ids,inv=np.unique(faces[labels[faces[:,0]]==i],return_inverse=True)
    parts.append((ids,inv.reshape(-1,3).tolist()))
def pose(f):
    s.frame_set(f//2,subframe=(f%2)/2)
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts=np.empty(len(m.vertices)*3,np.float32);ev.data.vertices.foreach_get('co',pts)
    assert np.isfinite(pts).all()
    return pts.reshape(-1,3)
summary={'triangles':tri,'joints':6,'clips':{},'seconds':0}
rest=None
for action in bpy.data.actions:
    rig.animation_data.action=action
    count=int(round(action.frame_range[1]*2))
    assert count==(120 if action.name.endswith('Wait') else 180)
    a=pose(0)
    if rest is None:rest=a.copy()
    trace=[];contacts=[];jump=0
    for f in range(count+1):
        p=pose(f)
        radius=np.linalg.norm(p[:,:2],axis=1)
        trees=[BVHTree.FromPolygons(p[ids].tolist(),polys,all_triangles=True) for ids,polys in parts[1:]]
        for k in range(5):
            n=len(trees[k].overlap(trees[(k+1)%5]))
            if n:contacts.append([f/60,k,n])
        tips=p[(labels>0)&(p[:,2]>(p[:,2].max()-.016))]
        rec=[round(f/60,4),round(float(radius.max()),5),round(float(p[:,2].max()),5),round(float(np.linalg.norm(tips[:,:2],axis=1).min()),5)]
        trace.append(rec)
        jump=max(jump,float(np.abs(p[labels==0]-rest[labels==0]).max()))
    close=float(np.abs(p-rest).max());op=float(np.abs(a-rest).max())
    summary['clips'][action.name]=dict(samples=count+1,range=list(action.frame_range),fixed_drift=jump,first=op,last=close,contacts=contacts,measurements=trace)
    print(action.name,count+1,jump,op,close,len(contacts),trace[::30],flush=True)
summary['seconds']=round(time.monotonic()-start,2)
with (d/'motion.json').open('x') as out:json.dump(summary,out,indent=2)
print('COMPLETE',summary['seconds'])
