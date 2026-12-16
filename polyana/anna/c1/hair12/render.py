exec(open('scene.py',encoding='utf8').read())
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for gpu in prefs.devices:gpu.use=gpu.type=='OPTIX'
assert any(gpu.use for gpu in prefs.devices)
sc.cycles.device='GPU'
sc.cycles.samples=24
sc.cycles.max_bounces=4
sc.cycles.seed=12
sc.cycles.use_adaptive_sampling=False
sc.cycles.use_denoising=True
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.use_persistent_data=True
cam=sc.camera
views={
'front':(0,0,(3,15,267),425,1080,1080),
'angle':(-42,6,(3,15,267),425,1080,1080),
'side':(-90,0,(3,20,267),425,1080,1080),
'back':(180,7,(3,15,267),425,1080,1080),
'bangs':(-18,1,(-40,-83,313),185,1280,1024),
'part':(-61,36,(-23,-66,362),182,1280,900),
'other':(90,0,(3,20,267),425,1080,1080),
'left':(131,16,(98,27,362),216,1120,1120),
'right':(-131,16,(-93,27,362),216,1120,1120)}
label,*todo=sys.argv[sys.argv.index('--')+1:]
for name in todo or views:
    a,h,target,size,w,y=views[name]
    r=math.radians(a)
    el=math.radians(h)
    D=Vector((math.sin(r)*math.cos(el),-math.cos(r)*math.cos(el),math.sin(el)))
    cam.location=D+Vector(target)*.001
    cam.rotation_euler=(-D).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=size*.001
    sc.render.resolution_x=w
    sc.render.resolution_y=y
    if label.startswith('test'):
        sc.cycles.samples=6
        sc.render.resolution_percentage=55
    out=wd/'raw'/f'{label}_{name}.png'
    assert not out.exists()
    sc.render.filepath=str(out)
    bpy.ops.render.render(write_still=True)
