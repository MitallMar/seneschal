"""Visual comparison of a copy of the weighted H mesh, using the original packed proof material."""
from mathutils import Vector
import bpy,sys
from pathlib import Path
out=Path(bpy.data.filepath).parent
args=sys.argv[sys.argv.index('--')+1:]
proof=Path(args[0]).resolve()
with bpy.data.libraries.load(str(proof),link=False) as (source,target):
    target.materials=['Hound']
    target.objects=['Proof','Large window','Sky','Edge']
    target.worlds=['Studio sky']
sc=bpy.context.scene
for o in target.objects:sc.collection.objects.link(o)
sc.camera=target.objects[0]
sc.world=target.worlds[0]
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.cycles.device='CPU'
sc.cycles.max_bounces=2
sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=False
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.render.resolution_percentage=100
sc.render.resolution_x=864
sc.render.resolution_y=588
o=bpy.data.objects['Hound']
o.data.materials[0]=target.materials[0]
rig=bpy.data.objects['Skeleton']
for spec in args[1:]:
    if spec=='pack':
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hound-proof.blend'),compress=True)
        continue
    name,i,side=spec.split(',')
    a=bpy.data.actions[name]
    rig.animation_data.action=a
    rig.animation_data.action_slot=a.slots[0]
    sc.frame_set(int(i))
    p=(rig.pose.bones['Chest'].matrix@rig.data.bones['Chest'].matrix_local.inverted())@Vector((-.20*int(side),.42,.825))
    d=Vector((-3.9*int(side),.45,2))
    camera=sc.camera
    camera.location=p+d
    camera.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=.683
    sc.render.filepath=str(out/(name+'-'+i+'-'+side+'.png'))
    bpy.ops.render.render(write_still=True)
