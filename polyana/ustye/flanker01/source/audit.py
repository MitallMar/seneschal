"""Reopen the authored Blender file and check fin roots and the narrowest split in motion."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils.bvhtree import BVHTree
sc=bpy.context.scene
rig,=[o for o in sc.objects if o.type=='ARMATURE']
obj,=[o for o in sc.objects if o.type=='MESH' and not o.hide_render]
me=obj.data
me.calc_loop_triangles()
assert len(rig.data.bones)==32 and len(bpy.data.actions)==27
def coords(o):
    d=np.empty(3*len(o.data.vertices),np.float32)
    o.data.vertices.foreach_get("co",d)
    return d.reshape(-1,3)
v=coords(obj)
edges=[[] for p in v]
for e in me.edges:
    a,b=e.vertices;edges[a].append(b);edges[b].append(a)
groups=[]
labels=np.full(len(v),-1,dtype=int)
for j in range(len(v)):
    if labels[j]>=0:continue
    q=[j];ids=[]
    while q:
        i=q.pop()
        if labels[i]>=0:continue
        labels[i]=len(groups);ids.append(i);q.extend(edges[i])
    groups.append(np.array(ids))
tri=np.array([list(t.vertices) for t in me.loop_triangles])
parts={}
for i,ids in enumerate(groups):
    pts=v[ids]
    name=None
    if pts[:,1].min()<-1.49:name='L' if pts[:,0].mean()<0 else 'R'
    if np.ptp(pts[:,1])>1.55:name='body'
    if name:
        lut=np.zeros(len(v),int)
        lut[ids]=np.arange(len(ids))
        parts[name]=(ids,lut[tri[labels[tri[:,0]]==i]].tolist())
        if name=='body':
            withers=pts[(pts[:,1]>.19)&(pts[:,1]<.5),2].max()
print('PARTS',list(parts),len(groups),'withers',withers,flush=True)
tips={k:v[ids,1].argmin() for k,(ids,tris) in parts.items() if k!='body'}
report={}
def tree(k,p):
    return BVHTree.FromPolygons(p[parts[k][0]].tolist(),parts[k][1],all_triangles=True)
for action in bpy.data.actions:
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    n=int(round(action.frame_range.y))
    rows=[]
    for i in range(n+1):
        sc.frame_set(i)
        points=coords(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        body=tree('body',points)
        leaves=[tree(k,points) for k in ('L','R')]
        contact=[len(body.overlap(t)) for t in leaves]
        l,r=[points[parts[k][0][tips[k]]] for k in ['L','R']]
        rows.append((min(contact),float(np.linalg.norm(l-r)),i))
    report[action.name]=[len(rows),min(rows)[0],min(r[1] for r in rows)]
output=dict(clips=report,withers=float(withers),frames=sum(q[0] for q in report.values()),parts=len(groups))
Path(sys.argv[-1]).write_text(json.dumps(output,indent=2))
print('RESULT',output['frames'],min(q[1] for q in report.values()),min(q[2] for q in report.values()))
assert all(q[1]>0 and q[2]>.23 for q in report.values()) and abs(withers-.95)<.01
