"""Close-up QA on Blender skin. Separate trig point, real jaw, lower neck, forelimbs."""
from pathlib import Path
import math,sys,bpy,json
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
folder=Path(bpy.data.filepath).parent
clips=json.loads((folder/'motion.json').read_text())['clips']
rig=bpy.data.objects['Skeleton']
mesh=bpy.data.objects['Hound']
sc=bpy.context.scene
def group(b):return mesh.vertex_groups[b].index
def verts(names):
    groups={group(name) for name in names}
    return {p.index for p in mesh.data.vertices if any(g.group in groups and g.weight>.5 for g in p.groups)}
all_jaw=verts(['Jaw'])
jaw={i for i in all_jaw if mesh.data.vertices[i].co.y>.83}
chest={i for i in verts(['Chest','Ribs','Neck']) if mesh.data.vertices[i].co.y<.59}
forelimbs=verts(['ScapL','ScapR','ArmL','ArmR','RadiusL','RadiusR','CarpusL','CarpusR','PawFL','PawFR'])
def poly(ids):return [tuple(f.vertices) for f in mesh.data.polygons if all(i in ids for i in f.vertices)]
audit=dict(chest=poly(chest),fore=poly(forelimbs))
print('lower jaw',len(jaw),'areas',[(k,len(v)) for k,v in audit.items()])
result={}
for key in ('strike','miss','prepare','bite','run'):
    if key not in clips:continue
    a=bpy.data.actions[key]
    rig.animation_data.action=a
    rig.animation_data.action_slot=a.slots[0]
    minima={k:(1e6,None) for k in audit}
    frames={}
    rows=clips[key]['root']
    for i,(_,x,z,rot) in enumerate(rows):
        sc.frame_set(i)
        evaluated=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        c=np.empty(len(evaluated.data.vertices)*3,dtype='f')
        evaluated.data.vertices.foreach_get('co',c)
        pts=c.reshape((-1,3))
        for label,polys in audit.items():
            bvh=BVHTree.FromPolygons(pts.tolist(),polys)
            dist=min(bvh.find_nearest(pts[k])[3] for k in jaw)*1000
            minima[label]=min(minima[label],(dist,i))
        if key in ['miss','strike'] and 13<=i<=21:
            projected=pts[list(all_jaw)]@np.array([[math.cos(rot),math.sin(rot),0],[-math.sin(rot),math.cos(rot),0],[0,0,1]])
            projected+=np.array([x,-z,0])
            p=projected[projected[:,1].argmax()]
            frames[i]=[float(p[0]),float(p[2]),-float(p[1])]
    result[key]=dict(clearance_mm=minima,front=frames)
    print(key,minima,'chin at frame 17',frames.get(17))
(folder/'contact.json').write_text(json.dumps(result,indent=2))
