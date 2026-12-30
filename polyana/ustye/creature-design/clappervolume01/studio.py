"""Blender 5.2.1 / independent animated volume pass over the original frame data."""
import bpy,sys,json,time,math,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,radians
O=Path(sys.argv[-1]);scene=bpy.context.scene
palette={
'base':'215861','green':'47a59b','rim':'85cabb','hot':'fd8059','ivory':'f4d6a5','peach':'de957d','nose':'864942',
'black':'19151c','milk':'fffff7','plum':'702e43','dark':'220f1c','lip':'b65161','stone':'364954'}
def rgb(name):
    x=palette[name]
    return tuple((int(x[j:j+2],16)/255)**2.2 for j in [0,2,4])+(1,)
def material(n):
    m=bpy.data.materials.new(n);m.diffuse_color=rgb(n);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=.18 if n=='black' else .82 if n=='stone' else .55
    return m
def create(name,data):
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj)
    return obj
def body(name,a,faces,colors,mats):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(a*.01,[],faces);mesh.update()
    assert not mesh.validate(),name
    obj=create(name,mesh)
    keys=sorted(set(colors))
    for k in keys:mesh.materials.append(mats[k])
    mesh.polygons.foreach_set('material_index',np.array([keys.index(i) for i in colors],'i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),'?'))
    return obj
def prepare(single=False):
    for obj in list(scene.objects):
        if obj.name.startswith('Ложе'):stone=obj
        else:obj.hide_set(True);obj.hide_render=True
    mats={n:material(n) for n in palette}
    stone.data.materials.clear();stone.data.materials.append(mats['stone'])
    angles=np.arange(100)*2*pi/100
    v=np.stack([np.cos(angles),np.sin(angles),angles*0],axis=1)
    floor=body('Ground',np.vstack([v*34,v*250]),[(i,i+100,(i+1)%100+100,(i+1)%100)for i in range(100)],['stone']*100,mats)
    skin=np.load(O/'Skin.npz');faces=json.loads((O/'Faces.json').read_text('utf8'))
    objs={}
    for k in skin.files:
        pts=skin[k]
        obj=body(k,pts[0],*faces[k],mats);objs[k]=obj
        if not single:
            key=obj.shape_key_add(name='Basis',from_mix=False)
            ks=obj.data.shape_keys;ks.use_relative=False
            key.interpolation='KEY_LINEAR'
            for i,verts in enumerate(pts[1:],2):
                kf=obj.shape_key_add(name='F%03d'%i,from_mix=False)
                kf.interpolation='KEY_LINEAR'
                kf.data.foreach_set('co',(verts*.01).astype('f').ravel())
            for f,tm in [(1,0),(330,kf.frame)]:
                ks.eval_time=tm;ks.keyframe_insert('eval_time',frame=f)
            act=ks.animation_data.action
            for bag in act.layers[0].strips[0].channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    scene.render.engine='CYCLES'
    scene.render.fps=60
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.compression=15
    scene.cycles.samples=6;scene.cycles.use_denoising=True
    scene.cycles.max_bounces=2;scene.cycles.diffuse_bounces=1;scene.cycles.glossy_bounces=1
    scene.render.use_persistent_data=True
    if not scene.world:scene.world=bpy.data.worlds.new('Studio')
    scene.world.use_nodes=True
    sky=scene.world.node_tree.nodes.get('Background')
    sky.inputs[0].default_value=(.51,.69,.78,1);sky.inputs[1].default_value=.46
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    def light(name,pos,power,size,color):
        data=bpy.data.lights.new(name,type='AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
        o=create(name,data);o.location=pos;o.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        o.hide_set(True)
    light('Softbox',(-.4,-.62,.92),17,.6,(1,.89,.77))
    light('Edge',(.28,.65,.52),15,.41,(.72,.89,1))
    light('Fill',(.45,-.18,.40),3.7,.53,(.94,.97,1))
    cam=create('Volume study',bpy.data.cameras.new('Studio'))
    scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.01;cam.data.clip_end=30;cam.hide_set(True)
    camera(0,0.)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            s=area.spaces.active;s.shading.color_type='MATERIAL';s.overlay.show_overlays=False
            s.shading.show_cavity=True;s.shading.light='STUDIO'
            s.region_3d.view_distance=1.12;s.region_3d.view_location=(.12,0,.03)
    scene.frame_set(1)
    scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
    if not single:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(O/'Volume.blend'),compress=True)
    return objs,dict(skin)
def ease(a,b,x):
    x=min(1.,max(0.,(x-a)/(b-a)))
    return x*x*(3-2*x)
def camera(mode,i):
    cam=scene.camera
    if mode==0:
        u=ease(27,267,i)
        x=14-14*u;z=1.55+5.4*ease(192,257,i)-3*ease(267,329,i)
        az,tilt,span=18,42,99-9.5*u-18*ease(276,324,i)
    elif mode==1:
        az,tilt,span=7,11,45.4
        x=26-4*ease(139,178,i);z=5.8
    elif mode==2:
        az,tilt,span=0,84,108-30*ease(252,314,i);x=8.5-8.5*ease(170,268,i);z=2.
    else:
        az,tilt,span=84,7,25.;x=26;z=6.
    a,e=radians(az),radians(tilt)
    vec=Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.location=Vector((x*.01,0,z*.01))+2.*vec
    cam.rotation_euler=vec.to_track_quat('Z','Y').to_euler();cam.data.ortho_scale=span*.01
    for k in 'ABCDE':
        bpy.data.objects[k].hide_render=mode==1 and k in 'EBD'
def gpu():
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.refresh_devices()
    for dev in p.devices:dev.use=(dev.type=='OPTIX')
    scene.cycles.device='GPU';scene.cycles.denoiser='OPTIX'
    scene.cycles.use_denoising=True
def test():
    objs,pts=prepare(True)
    gpu()
    scene.render.resolution_x=960;scene.render.resolution_y=540
    for v,i in [(0,0),(0,118),(0,155),(0,198),(0,234),(0,268),(0,322),(1,119),(1,144),(2,202),(2,243),(3,143)]:
        camera(v,i)
        for k,o in objs.items():
            o.data.vertices.foreach_set('co',(pts[k][i]*.01).ravel());o.data.update()
        scene.render.filepath=str(O/('T%d_%03d.png'%(v,i)))
        bpy.ops.render.render(write_still=True)
if '--test' in sys.argv:test()
elif '--save' in sys.argv:prepare()

def verify():
    ref=np.load(O.parent/'ClapperMotion01'/'Readback.npz')
    score={k:v for k,v in np.load(O/'Skin.npz').items()}
    assert len(score)==7 and scene.frame_end==330 and scene.render.fps==60
    assert (O.parent/'ClapperMotion01'/'Hunt.blend').is_file()
    assert hashlib.sha256((O.parent/'ClapperMotion01'/'Hunt.blend').read_bytes()).hexdigest().startswith('d7dc19ee8540')
    graph=bpy.context.evaluated_depsgraph_get()
    err=0.;ang=0.
    for i in range(330):
        scene.frame_set(i+1)
        for k,src in score.items():
            obj=bpy.data.objects[k].evaluated_get(graph)
            pos=np.empty(len(obj.data.vertices)*3,'f')
            obj.data.vertices.foreach_get('co',pos)
            err=max(err,np.abs(pos.reshape(-1,3)*100-src[i]).max())
        for obj,key,names in [('Хлопун • скелет','rig','names'),('Скребок • каркас','rat','limbs')]:
            bones=bpy.data.objects[obj].pose.bones
            actual=np.array([[bones[n].head[:],bones[n].tail[:]] for n in ref[names]])*100
            ang=max(ang,np.abs(actual-ref[key][i]).max())
    print('330 frames / surface, rig error in cm',err,ang)
    assert err<.001 and ang<.001
def render():
    gpu()
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=98
    scene.cycles.samples=10
    scene.render.resolution_y=1080
    scene.render.resolution_x=1920
    base=O/'Frames'
    base.mkdir(exist_ok=True)
    lo,hi=map(int,sys.argv[-3:-1])
    for f in range(lo,hi):
        file=base/('%04d.jpg'%f)
        if file.exists():raise RuntimeError('frame exists '+str(f))
        view,i=(0,f) if f<330 else ((1,86+(f-330)/3) if f<600 else (2,165+(f-600)*.5))
        scene.frame_set(int(i)+1,subframe=float(i%1))
        camera(view,i)
        scene.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
if '--verify' in sys.argv:verify()
elif '--shoot' in sys.argv:render()
