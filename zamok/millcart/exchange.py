"""One static FBX for a geometry and scale test. Source blend remains untouched."""
from pathlib import Path
import bpy as b, numpy as np
from mathutils import Vector
D=b.data;S=b.context.scene
out=Path(D.filepath).parent
assert S.unit_settings.scale_length==1
objects=list(S.objects)
assert all(o.type=='MESH' and not o.modifiers for o in objects)
def record(label):
    me=next(iter(b.context.scene.objects)).data
    ob=next(iter(b.context.scene.objects))
    assert len(b.context.scene.objects)==1 and me.uv_layers
    v=np.array([tuple(ob.matrix_world@p.co) for p in me.vertices])
    np.save(out/(label+'.npy'),v)
    print(label,len(v),len(me.loop_triangles),len(me.uv_layers),len(me.materials),v.min(0),v.max(0))
    return len(me.loop_triangles)
# Standardise the name of the one tiling UV set before joining.
for o in objects:
    assert len(o.data.uv_layers)==1,o.name
    o.data.uv_layers[0].name='UVMap'
    o.select_set(True)
b.context.view_layer.objects.active=D.objects['Deck']
b.ops.object.join()
ob=b.context.object;ob.name='SM_MillCart';ob.data.name=ob.name
b.ops.object.material_slot_remove_unused()
for i,m in enumerate(list(ob.data.materials)):
    name=m.name.replace(' | ','_').replace(' ','_').replace('.','_')
    new=D.materials.new(name+'_FBX')
    new.diffuse_color=m.diffuse_color[:]
    ob.data.materials[i]=new
src=record('before')
path=str(out/'SM_MillCart.fbx')
b.ops.export_scene.fbx(filepath=path,object_types={'MESH'},use_selection=True,apply_unit_scale=True,axis_forward='-Y',axis_up='Z',use_triangles=True,mesh_smooth_type='FACE',bake_anim=False)
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.fbx(filepath=path,use_custom_normals=True)
assert record('after')==src
