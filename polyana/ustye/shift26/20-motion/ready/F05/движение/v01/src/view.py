"""CPU Cycles turntable, orthographic cameras, no persistent changes to source."""
import bpy,sys,math,time
from pathlib import Path
from mathutils import Vector as V
from math import pi,cos,sin
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
id=rig.name[:3]
ob=next(o for o in scene.objects if o.type=='MESH' and o.name==id+'_Surface')
out=Path(bpy.data.filepath).parent
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0]
target=V((0,-.158,.23)) if id!='F02' else V((0,.13,.16))
scale=1.98 if id!='F02' else 1.15
size=540 if mode in ('quick','pose','wingtest','beaver') else 660 if mode in ('owl','stone','family') else 800
samples=5 if mode in ('quick','wingtest') else 18 if mode=='proof' else 8
if id=='F03':target.z=.37
if id=='F05':target=V((0,.24,.348));scale=1.96
if id=='F04':target=V((0,.026,.338));scale=.86
scene.render.engine='CYCLES';scene.cycles.device='CPU'
scene.render.threads_mode='FIXED';scene.render.threads=2
scene.cycles.samples=samples;scene.cycles.max_bounces=1;scene.cycles.use_denoising=False
scene.render.resolution_x=size;scene.render.resolution_y=size;scene.render.resolution_percentage=100
scene.render.film_transparent=False
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.63,.65,.69,1)
bg.inputs['Strength'].default_value=.32
cam=bpy.data.cameras.new('Ortho');cam.type='ORTHO';cam.ortho_scale=scale
obj=bpy.data.objects.new(cam.name,cam);scene.collection.objects.link(obj)
scene.camera=obj
def area(e,p,s,col):
    light=bpy.data.lights.new('Softbox','AREA')
    light.energy=e;light.shape='DISK';light.size=s;light.color=col
    o=bpy.data.objects.new(light.name,light);scene.collection.objects.link(o)
    o.location=p;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
area(185,(-1.6,-2.1,3.8),2.75,(1,.91,.79))
area(110,(2,1.3,1.9),2.5,(.77,.86,1))
area(22,(.8,-1.7,.1),1.8,(1,.81,.67))
area(38,(-.85,-.37,-2.),2.3,(.8,.89,1))
def snap(name,direction,clip=None,frame=1):
    if clip:
        rig.animation_data.action=bpy.data.actions[id+'_'+clip]
        scene.frame_set(frame)
    else:
        rig.data.pose_position='REST'
    obj.location=target+V(direction).normalized()*5
    obj.rotation_euler=(-V(direction)).to_track_quat('-Z','Y').to_euler()
    if tuple(direction)==(0,0,1):obj.rotation_euler=(0,0,0)
    scene.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    rig.data.pose_position='POSE'
t0=time.perf_counter()
if mode=='quick':
    snap('hero',(-1,-1.6,1.1))
    snap('front',(0,-1,0))
    snap('profile',(-1,0,0))
    snap('crown',(0,0,1))
    snap('base',(0,0,-1))
elif mode=='owl':
    for act,frames in [('Perch',[1,8,16,24,32,40,49]),('Open',[1,8,13,19,25,31,37]),('Launch',[1,5,7,10,14,19,25])]:
        for idx,d in enumerate([(-.48,-1,.21),(0,0,1)]):
            if act=='Perch':
                cam.ortho_scale=.89;target=V((0,.042,.334))
            else:
                cam.ortho_scale=2.1;target=V((0,-.077,.31))
            for fr in frames:snap(f'{act}_{idx}_{fr:02d}',d,act,fr)
    snap('ventral',(0,0,-1),'Open',37)
    snap('dorsal',(0,0,1),'Open',37)
elif mode=='stone':
    source=Path(args[1])
    old=set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(source),import_pack_images=False)
    for o in scene.objects:
        if o not in old and o.parent is None:
            o.location-=V((0,-1.66,1.422))
    cam.ortho_scale=2.52
    target=V((0,-.1,.18))
    shots=[('Perch',1),('Open',16),('Open',37),('Launch',7),('Launch',12),('Launch',18),('Launch',25)]
    for k,d in enumerate([(-.61,-1,.25),(-1,-.47,.12)]):
        for f,(act,fr) in enumerate(shots):
            rig.location=V((0,0,0))
            if act=='Launch':
                q=max(0,(fr-7)/18)
                rig.location=V((0,-1.45*q*q,-.36*q*q))
            target=V((0,-.1,.18))+rig.location*.76
            snap(f'Roost_{k}_{f+1:02d}',d,act,fr)
elif mode=='wingtest':
    cam.ortho_scale=2.1
    for name,frame in [('Open',1),('Open',13),('Open',20),('Open',27),('Open',37),('Launch',5),('Launch',11),('Launch',16),('Launch',25)]:
        for i,d in enumerate([(0,0,1),(-.39,-1,.29)]):
            snap(f'{name}_{i}_{frame:02d}',d,name,frame)
elif mode=='beaver':
    for act,frames in [('Wait',[1,8,16,24,32,40,49]),('Turn',[1,13,25,37,49,61,73]),('Slap',[1,12,25,29,31,34,49])]:
        target=V((-.115,.155,.324));cam.ortho_scale=2.32
        for k,d in enumerate([(-.63,-1,.49),(.31,-.34,1.35)]):
            for f in frames:snap(f'{act}_{k}_{f:02d}',d,act,f)
elif mode=='family':
    for k,d in enumerate([(-.84,-1,.48),(.38,-.29,1.3)]):
        for act,fr in [('Wait',1),('Turn',37),('Turn',73),('Slap',23),('Slap',31)]:
            center=V((0,.20,.353)) if act=='Wait' else V((-.105,.113,.353)) if act=='Turn' and fr==37 else V((-.207,0,.353))
            target=center;cam.ortho_scale=1.99
            snap(f'Load_{k}_{act}{fr}',d,act,fr)
    for k,d in enumerate([(-1,0,.035),(1,0,.07),(-.86,-1,.58),(0,0,1)]):
        target=V((0,.08,.512))
        cam.ortho_scale=.825
        snap(f'Fit_{k}',d,'Wait',1)
        for o in scene.objects:
            if o.name.startswith(('F05_Kit','F05_Bridge')):o.hide_render=True
        snap(f'Bare_{k}',d,'Wait',1)
        for o in scene.objects:
            if o.name.startswith(('F05_Kit','F05_Bridge')):o.hide_render=False
elif mode=='proof':
    if id=='F05':
        for item in scene.objects:
            if item.type=='MESH' and item!=ob:item.hide_render=True
    for n,d in zip(('01_front','02_nose_left','03_back','04_nose_right','05_top','06_bottom','07_diagonal'),[(0,-1,0),(1,0,0),(0,1,0),(-1,0,0),(0,0,1),(0,0,-1),(-1,-1.7,1.1)]):
        snap(n,d)
    grey=bpy.data.materials.new('Clay');grey.diffuse_color=(.42,.42,.42,1)
    orig=list(ob.data.materials)
    for i in range(len(orig)):ob.data.materials[i]=grey
    for n,d in zip(('01_front','02_nose_left','03_back','04_nose_right','05_top','06_bottom','07_diagonal'),[(0,-1,0),(1,0,0),(0,1,0),(-1,0,0),(0,0,1),(0,0,-1),(-1,-1.7,1.1)]):
        snap('clay_'+n,d)
    for i,mat in enumerate(orig):ob.data.materials[i]=mat
elif mode=='grip':
    import json
    sys.path.insert(0,str(Path(__file__).parent))
    from ribbon import xf
    records=json.loads((out/'grip.json').read_text())['poses']
    bpy.ops.mesh.primitive_cube_add(size=1)
    strap=bpy.context.object
    strap.name='Grip proof 36 x 8 x 200 mm'
    mat=bpy.data.materials.new('Vegetable tanned strap');mat.diffuse_color=(.21,.054,.024,1)
    strap.data.materials.append(mat)
    frames=[1,17,22,29,33,36,49]
    for k in range(2):
        for frame in frames:
            pose=records[(frame-1)*2]
            m=xf(pose['strip'])
            strap.matrix_world=m
            strap.dimensions=(.036,.008,.20)
            target=V((0,-.17,.36)) if k==0 else m.translation
            cam.ortho_scale=2.15 if k==0 else .57
            snap(f'Grip_{k}_{frame:02d}',(-1,-2,.93) if k==0 else (-.72,-1.7,.32),'Snatch',frame)
elif mode=='stress':
    for n,fr in [('Duck',1),('Duck',15),('Duck',24),('Duck',32),('Run',1),('Run',5),('Run',9),('Run',13),('Run',17)]:
        snap(n+str(fr)+'a',(-1,0,.03),n,fr)
        snap(n+str(fr)+'b',(1,0,-.17),n,fr)
elif mode in ('pose','brake','crawl'):
    bpy.ops.mesh.primitive_plane_add(size=2.8,location=(0,0,-.00015))
    plane=bpy.context.object
    mat=bpy.data.materials.new('Ground');mat.diffuse_color=(.29,.257,.214,1)
    plane.data.materials.append(mat)
    if id!='F02':
        clips=[('Sidestep',[1,6,11,16,21,26,31]),('Sweep' if id=='F01' else 'Snatch',[1,12,20,27,33,38,49] if id=='F01' else [1,17,22,29,33,36,49])]
        cams=[(-.8,-1.6,1.05),(.39,-.27,1.65)]
    else:
        clips=[('Run',[1,4,7,10,13,16,19]),('Duck',[1,10,17,25,32,41,49])]
        cams=[(-1,-.35,.27),(.96,-1.25,1.02)]
    if mode=='crawl':
        clips=[('Crawl',[1,3,7,11,15,19,25])]
    if mode=='brake':
        clips=[('Brake',[1,2,3,5,7,8,9] if id=='F02' else [1,3,5,7,9,11,13])]
    for clip,frames in clips:
        for i,d in enumerate(cams):
            for f in frames:snap(f'{clip}_{i}_{f:02d}',d,clip,f)
print('CPU_STILLS',mode,time.perf_counter()-t0)
