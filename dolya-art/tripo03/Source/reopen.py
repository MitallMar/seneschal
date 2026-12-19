"""Read back the assembled native study, checking the original quads and UVs, local maps, scale and ground."""
from pathlib import Path
import sys,bpy,json,math
from mathutils import Vector
base=Path(bpy.data.filepath).parent
bodies=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(bodies)==8
seen=set()
for obj in sorted(bodies,key=lambda o:o.name):
    report=json.loads((base/'Reports'/(obj.name+'_p2.json')).read_text(encoding='utf-8'))
    assert len(obj.data.uv_layers)>0
    assert sum(len(p.vertices)==4 for p in obj.data.polygons)==report['parts'][0]['quads']
    world=[obj.matrix_world@Vector(b) for b in obj.bound_box]
    z=min(v.z for v in world)
    h=max(v.z for v in world)-z
    assert abs(z)<.0001 and abs(h-obj['study_height_m'])<.0001,(obj.name,z,h)
    maps=set(t.image for t in obj.active_material.node_tree.nodes if t.type=="TEX_IMAGE")
    assert len(maps)==4 and all(im.packed_file and list(im.size)==[4096,4096] for im in maps)
    assert not maps.intersection(seen)
    seen.update(maps)
    print("READ",obj.name,"height",round(h,4),"z0",round(z,4),"maps",len(maps))
assert len(seen)==32 and not bpy.data.libraries
print("REOPEN_OK",len(bodies),len(seen))
