"""Independent Blender background import of a scaled static GLB. No render and no save."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
p=Path(sys.argv[-1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.import_scene.gltf(filepath=str(p))=={'FINISHED'}
bpy.context.view_layer.update()
o,=[x for x in bpy.context.scene.objects if x.type=='MESH']
d=o.data
d.calc_loop_triangles()
expected=json.loads((p.parent/'mesh.json').read_text(encoding='utf-8'))
assert len(d.loop_triangles)==expected['triangles']
assert all(abs(a-b)<1.e-5 for a,b in zip(o.dimensions,expected['dimensions_blender']))
assert len(d.uv_layers)==1 and len([i for i in bpy.data.images if i.packed_file])>=3
assert abs(min((o.matrix_world@Vector(v))[2] for v in o.bound_box))<1.e-5
hits=[]
for x in (-.06,0,.06):
    for y in (-.08,0,.08):
        w=o.matrix_world.inverted()
        ok,loc,n,i=o.ray_cast(w@Vector((x,y,-1)),w.to_3x3()@Vector((0,0,1)))
        hits.append([x,y,round((o.matrix_world@loc)[2],5) if ok else None])
info=dict(blender=bpy.app.version_string,triangles=len(d.loop_triangles),dimensions=list(o.dimensions),uv=d.uv_layers.active.name,packed=[dict(size=list(i.size),name=i.name) for i in bpy.data.images if i.packed_file],underside_from_below=hits)
with (p.parent/'reopened.json').open('x',encoding='utf-8') as f:json.dump(info,f,ensure_ascii=False,indent=2)
print('VERIFIED '+json.dumps(info,ensure_ascii=False))
