import bpy,sys,numpy as np,math
from pathlib import Path
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='Пятнистая жаба • 141 мм'
s.unit_settings.system='METRIC';s.unit_settings.length_unit='CENTIMETERS'
s.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='OPTIX';prefs.refresh_devices()
    for dev in prefs.devices:dev.use=dev.type=='OPTIX'
    if any(dev.use for dev in prefs.devices):s.cycles.device='GPU'
except Exception as e: print(e)
s.cycles.samples=16;s.cycles.use_denoising=True;s.cycles.max_bounces=5
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Сумерки');s.world.color=(.16,.19,.23);s.view_settings.exposure=-.49
def coll(name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
animal=coll('01  •  Жаба');setup=coll('02  •  Фотостудия')
def link(name,data,collection=setup):
    o=bpy.data.objects.new(name,data);collection.objects.link(o);return o
def mat(name,color,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
    n=m.node_tree.nodes;pr=next(a for a in n if a.type=='BSDF_PRINCIPLED')
    pr.inputs['Base Color'].default_value=m.diffuse_color;pr.inputs['Roughness'].default_value=rough
    return m,pr
def obj(name,V,F,m,color=None,c=animal):
    me=bpy.data.meshes.new(name)
    me.vertices.add(len(V));me.vertices.foreach_set('co',(np.array(V,dtype='f')*.001).ravel())
    me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.astype('i').ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,F.shape[1],dtype='i'))
    me.polygons.foreach_set('use_smooth',np.ones(len(F),dtype=bool));me.update()
    ob=link(name,me,c);me.materials.append(m)
    if color is not None:
        attr=me.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='POINT')
        attr.data.foreach_set('color',np.column_stack((color,np.ones(len(V),'f'))).astype('f').ravel())
        me.color_attributes.active_color=attr
    return ob
def aim(o,pos,target):
    o.location=Vector(pos)*.001;o.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
def light(name,position,size,power,color,ratio=1):
    a=bpy.data.lights.new(name,'AREA');a.energy=power;a.shape='RECTANGLE';a.size=size*.001;a.size_y=a.size*ratio;a.color=color
    if name in ['Отражатель','Окно','Блик']:a.shape='DISK'
    o=link(name,a);aim(o,position,(0,-15,28))
    if name=='Заполняющий':o.visible_glossy=False
light('Окно',(-110,-155,207),141,1.08,(1,.94,.86),1.32)
light('Отражатель',(144,-108,134),134,.45,(.77,.88,1),.68)
light('Контровой',(50,122,158),136,1.25,(1,.955,.88),.52)
light('Блик',(35,-182,121),16,.078,(1,.97,.9),.33)
light('Заполняющий',(9,-165,38),157,.139,(.8,.89,1),.43)
floor,fp=mat('Фон • графит',(.067,.079,.072),.82)
plane=obj('Подиум',np.array([[-10000,-10000,0],[10000,-10000,0],[10000,10000,0],[-10000,10000,0]]),np.array([[0,1,2,3]]),floor,None,setup)
def sand():
    root=Path.home()/'Documents/Codex/2026-12-11/x20/work/sand_03'
    if not root.is_dir():return
    floor.name='Грунт  •  Sand 03  /  Poly Haven'
    nt=floor.node_tree; link=nt.links.new
    def node(t,x,y):
        n=nt.nodes.new(t);n.location=(x,y);return n
    tc=node('ShaderNodeTexCoord',-1260,0)
    mp=node('ShaderNodeMapping',-1030,0);link(tc.outputs['Object'],mp.inputs[0]);mp.inputs['Scale'].default_value=(1.68,1.68,1.68);mp.inputs['Location'].default_value=(.38,.56,0)
    def tex(name,y):
        im=bpy.data.images.load(str(root/('sand_03_'+name+'_4k.jpg')))
        if name!='diff':im.colorspace_settings.name='Non-Color'
        im.pack()
        t=node('ShaderNodeTexImage',-800,y);t.image=im
        link(mp.outputs[0],t.inputs[0]);return t.outputs[0]
    a=node('ShaderNodeHueSaturation',-475,405);a.inputs['Saturation'].default_value=.6;a.inputs['Value'].default_value=.57
    link(tex('diff',440),a.inputs['Color']);link(a.outputs[0],fp.inputs[0])
    link(tex('rough',112),fp.inputs['Roughness'])
    nm=node('ShaderNodeNormalMap',-430,-235);nm.space='OBJECT';nm.inputs['Strength'].default_value=.86
    link(tex('nor_gl',-225),nm.inputs['Color']);link(nm.outputs[0],fp.inputs['Normal'])
sand()
def camera(name,pos,target,lens):
    a=bpy.data.cameras.new(name);a.lens=lens;a.clip_start=.001;a.clip_end=8
    o=link(name,a);aim(o,pos,target);return o
cams=[camera('01  •  Портрет',(192,-312,124),(0,-5,28),67),camera('02  •  Профиль',(374,-25,112),(0,0,29),71),camera('03  •  Вид сверху',(0,0,397),(0,0,0),67),camera('04  •  Анфас',(0,-350,110),(0,-8,29),66),camera('05  •  Макро',(86,-182,86),(8,-47,46),56)]
for i in [0,4]:
    a=cams[i].data.dof;a.use_dof=True;a.aperture_fstop=35 if i==0 else 40
    a.focus_distance=(cams[i].location-Vector((.026,-.058,.056))).length+.002
def render(cam,w,h,path):
    s.camera=cams[cam];s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(Path(path).resolve());bpy.ops.render.render(write_still=True)
clay='clay' in sys.argv
base=np.load('work/base.npz' if clay else 'work/skin.npz')
if clay:
    m,p=mat('Clay',(.34,.235,.14),.52)
    o=obj('Жаба',base['V'],base['F'],m)
    for sign in [-1,1]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=80,ring_count=48,radius=.00834,location=(.0234*sign,-.0533,.055))
        bpy.context.object.data.materials.append(mat('Eye',(.045,.033,.016),.19)[0])
    s.cycles.samples=5
    for i in [0,1,2,3]:render(i,780,550 if i!=2 else 780,'work/c%d.png'%i)

def pigment(m,p):
    nd=m.node_tree.nodes;L=m.node_tree.links.new
    a=nd.new('ShaderNodeVertexColor');a.layer_name='Pigment';a.location=(-600,340)
    L(a.outputs[0],p.inputs['Base Color'])
    return nd,L,a
def skin():
    m,p=mat('Кожа  •  мох и слоновая кость',(.21,.21,.08),.415)
    p.inputs['Specular IOR Level'].default_value=.31
    nd,L,a=pigment(m,p)
    def node(t,x,y):
        n=nd.new(t);n.location=(x,y);return n
    tc=node('ShaderNodeTexCoord',-1260,0)
    def noise(scale,x,y,detail):
        n=node('ShaderNodeTexNoise',x,y);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=.64
        L(tc.outputs['Object'],n.inputs[0]);return n.outputs[0]
    pores=noise(2590,-920,-320,3.8);grain=noise(845,-915,40,4.2)
    def bump(src,x,y,d,strength):
        b=node('ShaderNodeBump',x,y);b.inputs['Distance'].default_value=d;b.inputs['Strength'].default_value=strength;L(src,b.inputs['Height']);return b
    b=bump(grain,-535,-185,.00024,.44);c=bump(pores,-290,-210,.000118,.42)
    L(b.outputs[0],c.inputs['Normal']);L(c.outputs[0],p.inputs['Normal'])
    rough=node('ShaderNodeMapRange',-550,90);rough.inputs[3].default_value=.205;rough.inputs[4].default_value=.57
    L(grain,rough.inputs[0]);L(rough.outputs[0],p.inputs['Roughness'])
    mult=node('ShaderNodeMixRGB',-300,355);mult.blend_type='OVERLAY';mult.inputs[0].default_value=.65
    L(a.outputs[0],mult.inputs[1]);L(pores,mult.inputs[2]);L(mult.outputs[0],p.inputs['Base Color'])
    return m
def eyeball(sign):
    # spherical corneal dome, iris fibres and bicoloured horizontal pupil border
    rng=np.random.default_rng(591+sign)
    m,p=mat('Роговица  •  '+('L' if sign==1 else 'R'),(.1,.085,.025),.092)
    p.inputs['Specular IOR Level'].default_value=.385
    pigment(m,p)
    K=480;T=204
    az=np.arange(K)*2*np.pi/K
    th=np.r_[np.linspace(.006,1.42,T-33),np.linspace(1.45,np.pi-.055,33)]
    a,r=np.meshgrid(az,th);a=a.ravel();r=r.ravel()
    U=np.sin(r)*np.cos(a)*8.34;H=np.sin(r)*np.sin(a)*8.34;D=np.cos(r)*8.34
    xx=.72*U+.693974*(.98869*D-.15*H)
    yy=.693974*U-.72*(.98869*D-.15*H)
    zz=.98869*H+.15*D
    V=np.stack([sign*(23.4+xx),-53.3+yy,55+zz],1)
    def transform(A):
        t=np.clip((-A[:,1]-23)/26,0,1)
        A[:,0]+=.058*(A[:,1]+28)*t*t*(3-2*t)
        return A
    V=transform(V)
    # orient both lateral eyes a few degrees toward the muzzle
    u=U+.125*D;v=H+.048*D+.053*u
    rad=np.hypot(u,v);a=np.arctan2(v,u)
    q=np.hypot(u/5.8,v/(1.79+.33*np.exp(-((abs(u)-2.4)/1.8)**2)))+.059*(u/5.9)**6
    def rand(k):
        vals=rng.normal(size=k)
        return np.interp((a/(2*np.pi)*k+.4*np.sin(rad*2))%k,np.arange(k+1),np.r_[vals,vals[0]])
    fib=.13*rand(231)+.072*rand(84)+.055*rand(37)+.216*rng.normal(size=len(u))+.15*np.sin(14*rad+rand(81)*2)+.13*np.cos(5*rad+rand(43))
    def cl(x):return np.clip(x,0,1)
    def rgb(a,b,c):return (np.array((a,b,c))/255)**2.2
    t=cl(.51+fib+.17*v/6-.35*np.exp(-((rad-5.64)/.45)**2))
    C=rgb(26,24,15)+(rgb(188,181,106)-rgb(26,24,15))*(t**1.55)[:,None]
    C*=cl((6.45-rad+.18*rand(88))/.89)[:,None]
    C+=rgb(21,24,18)
    C+=np.exp(-((q-1.08)/.095)**2)[:,None]*rgb(92,75,31)
    C*=cl((q-1+.023*rand(105))/.039)[:,None]
    C[D<0]=0;C+=rgb(5,6,6)
    i=np.arange((T-1)*K);j=(i//K)*K+(i+1)%K
    F=np.r_[np.stack([i,j,j+K],1),np.stack([i,j+K,i+K],1)]
    i=np.arange(K);j=(i+1)%K;last=(T-1)*K
    F=np.r_[F,np.stack([i*0+len(V),j,i],1),np.stack([i*0+len(V)+1,i+last,j+last],1)]
    V=np.r_[V,[V[:K].mean(0),V[-K:].mean(0)]];C=np.r_[C,[C[0],C[-1]]]
    if sign==1:F=F[:,::-1].copy()
    ob=obj('Глаз  •  '+('L' if sign==1 else 'R'),V,F,m,C)
    center=Vector(V.mean(0))*.001
    from mathutils import Matrix
    ob.data.transform(Matrix.Translation(-center));ob.location=center
    ob.parent=o
    return ob
if not clay:
    o=obj('Жаба  •  Скульпт',base['V'],base['F'],skin(),base['C'])
    eyes=[eyeball(sign) for sign in [1,-1]]
    for ob in [o]+eyes:print(ob.name,ob.data.validate(),len(ob.data.vertices),len(ob.data.polygons))
    if 'preview' in sys.argv:
        s.cycles.samples=19
        for i in [0,4,3]:render(i,1024,728 if i!=2 else 1024,'work/p%d.png'%i)

    if 'final' in sys.argv:
        s.camera=cams[0]
        s.render.resolution_x=2048;s.render.resolution_y=1440
        s.render.filepath='//Portrait.png'
        s.cycles.samples=64;s.cycles.preview_samples=14;s.cycles.use_preview_denoising=True
        s.cycles.adaptive_threshold=.015
        o['Длина тела, мм']=141.03
        o['Окраска']='Pigment • атрибут цвета на вершинах'
        for ob in setup.objects:ob.hide_select=True
        bpy.context.view_layer.objects.active=o;o.select_set(True)
        bpy.context.view_layer.update()
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D':
                    sp=area.spaces.active;sp.clip_start=.0008;sp.clip_end=30;sp.overlay.show_overlays=False
                    sp.lens=55;sp.region_3d.view_distance=.293
                    sp.region_3d.view_location=(0,-.005,.028)
                    sp.region_3d.view_rotation=cams[0].rotation_euler.to_quaternion()
                    sp.region_3d.view_perspective='PERSP'
                    sp.shading.color_type='VERTEX'
                    if screen==bpy.context.screen:
                        sp.shading.type='RENDERED'
                        sp.shading.use_scene_lights_render=True;sp.shading.use_scene_world_render=True
        print('SIZE',tuple(o.dimensions),flush=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path('outputs/Spotted Toad.blend').resolve()),compress=True)
        render(0,2048,1440,'outputs/Portrait.png')
        s.cycles.samples=40
        render(4,1600,1120,'outputs/Detail.png')
        render(1,1440,960,'outputs/Profile.png')
        render(2,1440,1440,'outputs/Dorsal.png')
        render(3,1440,960,'outputs/Front.png')

