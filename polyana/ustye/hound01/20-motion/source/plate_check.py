"""Verify the blade points and shoulder in the final bound mesh."""
from pathlib import Path
import bpy,sys,json
from mathutils.bvhtree import BVHTree as Tree
import numpy as np
mesh=bpy.data.objects['Hound']
rig=bpy.data.objects['Skeleton']
sc=bpy.context.scene
def coords(o):
    n=len(o.data.vertices)
    p=np.empty(3*n,dtype=np.float32)
    o.data.vertices.foreach_get('co',p)
    return p.reshape(n,3)
rest=coords(mesh)
edges=[[] for _ in rest]
for e in mesh.data.edges:
    a,b=e.vertices
    edges[a].append(b)
    edges[b].append(a)
groups=[]
labels=np.full(len(rest),-1,dtype=int)
for i in range(len(labels)):
    if labels[i]>=0:continue
    stack=[i]
    indices=[]
    while stack:
        j=stack.pop()
        if labels[j]!=-1:continue
        labels[j]=len(groups)
        indices.append(j)
        stack.extend(edges[j])
    groups.append(np.array(indices))
tris=np.array([list(t.vertices) for t in mesh.data.loop_triangles])
parts={}
for i,g in enumerate(groups):
    pts=rest[g]
    x,y,z=pts.mean(axis=0)
    side='R' if x>0 else 'L'
    lo=pts.min(axis=0)
    hi=pts.max(axis=0)
    key=None
    if y>0 and hi[2]>.9 and lo[2]<.02:key='fore'+side
    elif .55<hi[1]<.61 and .74<lo[2]<.76 and abs(x)>.15:key='plate'+side
    if not key: continue
    local=np.zeros(len(rest),int)
    local[g]=np.arange(len(g))
    sub=local[tris[labels[tris[:,0]]==i]]
    parts[key]=(g,sub.tolist())
    print(key,len(g),lo,hi)
assert len(parts)==4,parts.keys()
summary={}
for action in bpy.data.actions:
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    values=[]
    for i in range(round(action.frame_range[1])+1):
        sc.frame_set(i)
        points=coords(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        for s in 'LR':
            fg,ft=parts['fore'+s]
            pg,pt=parts['plate'+s]
            f=Tree.FromPolygons(points[fg].tolist(),ft,all_triangles=True)
            b=Tree.FromPolygons(points[pg].tolist(),pt,all_triangles=True)
            pairs=f.overlap(b)
            max_y=max((rest[pg[pt[j]],1].max() for k,j in pairs),default=0)
            # Signed distance from the outermost blade ring to the closest shoulder.
            tip=pg[rest[pg,1]>.584]
            gap=[]
            for j in tip:
                q,n,_,distance=f.find_nearest(points[j])
                gap.append(1000*distance*(1 if n.dot(points[j]-q)>=0 else -1))
            values.append((i,s,len(pairs),float(max_y),min(gap)))
    summary[action.name]=dict(min_touch=min(v[2] for v in values),tip_limit=max(v[3] for v in values),
        nearest=min(values,key=lambda v:v[4]),tip_gap_mm=min(v[4] for v in values))
    print(action.name,summary[action.name],flush=True)
(Path(bpy.data.filepath).parent/'tips.json').write_text(json.dumps(summary,indent=2))
