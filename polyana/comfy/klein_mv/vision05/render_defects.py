"""Render selected projections from independent in-memory variants. Never save over the source."""
import bpy,math,hashlib,sys
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()=='c7686164483556cccc7fc67ef039b1010b4b90da2b632ebeebf69281c8845a82'
s=bpy.context.scene
body=bpy.data.objects['Ferryman token']
assert s.camera.data.type=='ORTHO' and len(body.children)==4
def render(slot,angle,blocked):
    dest=out/(slot+'.png')
    assert not dest.exists()
    body.rotation_euler.z=math.radians(angle)
    bpy.context.view_layer.update()
    hit=s.ray_cast(bpy.context.evaluated_depsgraph_get(),s.camera.location,Vector((0,1,0)))[0]
    assert hit==blocked
    print('CENTER_RAY',slot,hit,flush=True)
    s.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

center,=[o for o in body.children if o.location.y<0 and abs(o.location.x)<1e-6]
center.hide_render=True
render('F',0,False)
center.hide_render=False
center.location.y*=-1
# Cap the bore on the back of this view only.
bpy.ops.mesh.primitive_cylinder_add(vertices=192,radius=.0162,depth=.001,
    location=(0,.0041,0),rotation=(math.pi/2,0,0))
cap=bpy.context.object
cap.parent=body
cap.data.materials.append(body.data.materials[0])
render('B',180,True)
cap.hide_render=True
center.location.y*=-1
body.scale.y=1.8
assert len(body.data.polygons)==24*192
for f in body.data.polygons:
    band=f.index//192
    if band in (9,13): f.material_index=3
    if band==11: f.material_index=0
render('R',90,True)
