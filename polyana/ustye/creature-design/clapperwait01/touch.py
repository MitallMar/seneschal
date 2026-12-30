"""Report approximate proxy contacts; proximity is not a force measurement."""
import sys,bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
s=bpy.context.scene
graph=bpy.context.evaluated_depsgraph_get()
rings={}
depth={}
# The first 842 faces are the trunk and head loft. The last 350 are the tail.
frames=range(1,361) if '--all' in sys.argv else range(195,275)
if '--half' in sys.argv:frames=[i/2 for i in range(2,721)]
for fr in frames:
    s.frame_set(int(fr),subframe=fr%1)
    for k in ['Mouse','A','E','Throat','B','C','D']:
        o=bpy.data.objects[k].evaluated_get(graph);mesh=o.data
        if k=='Mouse':
            points=[v.co.copy() for v in mesh.vertices]
            animal=BVHTree.FromObject(o,graph)
            if fr==200:
                shifted=BVHTree.FromPolygons([p-Vector((0,0,.014)) for p in points],
                    [p.vertices[:] for p in mesh.polygons])
            continue
        tree=BVHTree.FromObject(o,graph)
        if fr==200 and k=='A':assert tree.overlap(shifted)
        pairs=tree.overlap(animal)
        if not pairs:continue
        if '--faces' in sys.argv:print(fr,k,pairs[:5])
        for line in ['Torso','Tail','Paws']:
            ids={j for _,j in pairs if (line=='Torso' and j<842) or (line=='Tail' and j>=3022) or (line=='Paws' and 842<=j<3022)}
            if not ids:continue
            rings.setdefault((k,line),[]).append(fr)
            obj=bpy.data.objects['Mouse'].evaluated_get(graph).data
            indices={v for j in ids for v in obj.polygons[j].vertices}
            for j in indices:
                p=points[j]
                q,n,_,d=tree.find_nearest(p)
                if (p-q).dot(n)<0:
                    depth[k,line]=max(depth.get((k,line),(0,0)),(round(1000*d,2),fr,j,tuple(round(x*100,1) for x in p),tuple(round(x,1) for x in n)))
    if '--debug' in sys.argv and fr%3==0:
        print(fr,depth);depth.clear()
for k,v in sorted(rings.items()):
    print(k,'range',min(v),max(v),'n',len(v),'near pierced triangles mm/frame',depth.get(k))
print('Tested',len(frames),'frames / pairs with overlaps',sum(len(v) for v in rings.values()))
if '--debug' not in sys.argv:assert not rings
