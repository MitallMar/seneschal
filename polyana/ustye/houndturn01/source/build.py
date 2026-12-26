"""Add new actions to a copy of the exact native rig. Only export new actions for appending."""
import bpy,sys,json,hashlib
from pathlib import Path
src=Path(__file__).parent
out=Path(sys.argv[sys.argv.index('--')+1])
sys.path[:0]=[str(src),str(out.parent.parent/'motion')]
import export_turn as writer
import turns
from anatomy import *
source=Path(bpy.data.filepath).parent
book=json.loads((source/'motion.json').read_text())
rig,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
assert len(rig.data.bones)==32 and set(bpy.data.actions.keys())==set(book['clips'])
assert len(book['clips'])==25 and not out.joinpath('Hound.blend').exists()
old=set(book['clips'])
defs=turns.library()
diagnostics={}
for name,(n,fn,loop,events) in defs.items():
    (a,slot),meta=writer.fill(rig,name,n,fn,loop,events)
    meta['states']=['stand','stand']
    book['clips'][name]=meta
    if name=='leapLeft180':show=(a,slot,n)
    heights=[];reach=[];shortest=[]
    for i in range(n+1):
        p=fn(i);t=p.pose()
        heights.append((p.front.z+p.hip.z)/2)
        reach.append(max(p.extent.values()))
        shortest.append(min((t['Paw'+l][0]-t['Paw'+r][0]).length for l in LEGS for r in LEGS if l!=r))
    diagnostics[name]=dict(max_reach_m=max(reach),min_spacing_m=min(shortest),height_offsets_m=heights)
(out/'movement.json').write_text(json.dumps(diagnostics,indent=2))
(out/'motion.json').write_text(json.dumps(book,ensure_ascii=False,separators=(',',':')))
rig.animation_data.action,rig.animation_data.action_slot=show[:2]
scene=bpy.context.scene
scene.frame_start=0;scene.frame_end=show[2];scene.frame_set(0)
writer.active(rig)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hound.blend'),compress=True)
for k in old:bpy.data.actions.remove(bpy.data.actions[k])
assert set(bpy.data.actions.keys())==set(defs)
ok=bpy.ops.export_scene.gltf(filepath=str(out/'extra.glb'),export_format='GLB',export_normals=True,export_tangents=True,
    export_vertex_color='NONE',export_texcoords=True,export_materials='EXPORT',
    export_animation_mode='ACTIONS',export_animations=True,export_frame_range=False,export_force_sampling=True,
    export_optimize_animation_size=False,export_anim_single_armature=True,export_skins=True,export_influence_nb=4,
    export_leaf_bone=False,export_all_influences=False,export_yup=True,export_morph=False)
assert ok=={'FINISHED'}
print("TURN PASS",len(defs))
