"""Blender background input F01.blend --python add.py -- output_folder."""
from pathlib import Path
import bpy,sys,json,time,shutil
sys.path.insert(0,str(Path(__file__).parent))
from ambush import Ambush
from build import animate
from compare_glb import compare
start=time.perf_counter()
source=Path(bpy.data.filepath);out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
assert source.stem=='F01' and not (out/'READY.md').exists()
for name in ['atlas.json','anchors.json']:shutil.copyfile(source.parent/name,out/name)
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
assert len(rig.data.bones)==34
animate(rig,Ambush())
for n,name in [(1,'Concealed'),(10,'Reveal'),(22,'Warning'),(28,'Pause'),(34,'Sweep'),(43,'Low strike'),(46,'Withdraw'),(58,'Neutral')]:
    bpy.context.scene.timeline_markers.new(name,frame=n)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01.blend'),compress=True)
glb=out/'K01.glb'
bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',export_yup=True,export_skins=True,
                         export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,
                         export_force_sampling=True,export_frame_step=1,export_vertex_color='ACTIVE',
                         export_anim_slide_to_zero=True,export_optimize_animation_size=True,
                         export_morph=False,export_rest_position_armature=True,export_extras=False)
data=compare(source.with_suffix('.glb'),glb)
print(data)
assert all(data[q] for q in ['layers','skin_joints','bind']) and all(not item['different'] for item in data['common_clips'].values())
assert data['added']==['Ambush'] and not data['removed']
(out/'diff.json').write_text(json.dumps(data,indent=2))
print('SECONDS',time.perf_counter()-start)
