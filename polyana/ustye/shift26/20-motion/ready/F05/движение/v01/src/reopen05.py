"""F05 round trip. Read the actual binary and compare rest surfaces as unordered coordinates."""
import bpy,numpy as np,sys,json
from pathlib import Path
src=Path(bpy.data.filepath)
def rest():
    bodies={}
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or not o.name.startswith('F05_'):continue
        vs=sorted(set(tuple(round(v,5) for v in o.matrix_world@p.co) for p in o.data.vertices))
        bodies[o.name]=dict(vertices=np.array(vs),material=o.data.materials[0].name,uv=len(o.data.uv_layers),color=len(o.data.color_attributes))
    return bodies
original=rest()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src.with_suffix('.glb')))
observed=rest()
rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
print('round trip',sorted(original),sorted(observed),'rigs',len(rigs),'actions',[a.name for a in bpy.data.actions])
assert len(rigs)==1 and len(rigs[0].data.bones)==19 and len(bpy.data.actions)==3
assert set(original)==set(observed)
result={}
for key,q in original.items():
    orig=q['vertices'];new=observed[key]['vertices']
    assert len(orig)==len(new)
    delta=np.linalg.norm(orig-new,axis=1)
    data=result[key]=dict(unique=len(orig),max_delta_mm=float(delta.max()*1000),material=observed[key]['material'],uv=observed[key]['uv'],color=observed[key]['color'])
    assert data['max_delta_mm']<.1 and q['material']==data['material'] and data['uv']==1 and data['color']==1,data
print('Roundtrip matched',result)
(src.parent/'roundtrip.json').write_text(json.dumps(result,indent=2))
