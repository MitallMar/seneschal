exec(open('chin.py',encoding='utf8').read())
import math
from mathutils import Vector

tag=sys.argv[-1]
check(tag)
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for gpu in prefs.devices:gpu.use=gpu.type=='OPTIX'
assert any(gpu.use for gpu in prefs.devices)
scene.cycles.device='GPU'
scene.cycles.samples=24
scene.cycles.max_bounces=4
scene.cycles.seed=12
scene.cycles.use_adaptive_sampling=False
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.use_persistent_data=True
cam=scene.camera
cam.data.type='ORTHO'
for view,angle in [('three',-37),('front',0),('other',37),('side',90),('reverse',-90)]:
    theta=math.radians(angle)
    direction=Vector((math.sin(theta),-math.cos(theta),0))
    target=Vector((.003,.014,.265))
    cam.location=target+direction
    cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=.408
    scene.render.resolution_x=scene.render.resolution_y=1280
    file=wd/'raw'/f'{tag}_{view}.png'
    assert not file.exists()
    scene.render.filepath=str(file)
    bpy.ops.render.render(write_still=True)
    if tag=='repeat':break
