"""Verify the blade points and shoulder in the final bound mesh."""
from pathlib import Path
import bpy,sys,json
from mathutils.bvhtree import BVHTree as Tree
import numpy as np
mesh=bpy.data.objects['Matron']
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


assert len(bpy.data.actions)==33 and len(rig.data.bones)==32
def find(n,side=0):
    idx,=[i for i,g in enumerate(groups) if i<len(groups)-2 and len(g)==n and (not side or rest[g,0].mean()*side>0)]
    return idx
ids={'body':find(2584),'crest':len(groups)-2,'scar':len(groups)-1,'scale':1}
for side,tag in [(-1,'L'),(1,'R')]:
    for k,n in [('fore',858),('inner',360),('mid',306),('lower',324)]:
        ids[tag+k]=find(n,side)
assert len(groups[ids['crest']])==324
geometry={}
for k,i in ids.items():
    g=groups[i]
    local=np.zeros(len(rest),int)
    local[g]=np.arange(len(g))
    sub=local[tris[labels[tris[:,0]]==i]]
    geometry[k]=(g,sub.tolist())
def tree(k):
    g,f=geometry[k]
    return Tree.FromPolygons(points[g].tolist(),f,all_triangles=True)
checks={'crest':['body','scale'],'scar':['body']}
for side in 'LR':
    for k in ['inner','mid','lower']:
        checks[side+k]=['body',side+'fore']+[side+q for q in ['inner','mid','lower'] if k!=q]
assert len(groups[ids['scar']])==173
report={k:[100000,'',0] for k in checks}
total=0
for action in bpy.data.actions:
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    for i in range(round(action.frame_range[1])+1):
        sc.frame_set(i)
        points=coords(mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        trees={k:tree(k) for k in ids}
        attached={'body','scale','Lfore','Rfore'}
        graph={}
        for k,edges in checks.items():
            graph[k]={q:len(trees[k].overlap(trees[q])) for q in edges}
            value=sum(graph[k].values())
            if value<report[k][0]:report[k]=[value,action.name,i]
        for _ in range(3):
            attached.update(k for k in graph if any(n and q in attached for q,n in graph[k].items()))
        if not set(checks)<=attached:print('DISCONNECTED',action.name,i,set(checks)-attached,flush=True)
        total+=1
        assert set(checks)<=attached
print('PASS',total,report)
Path(sys.argv[-1]).write_text(json.dumps(dict(samples=total,minimum=report),indent=2))
