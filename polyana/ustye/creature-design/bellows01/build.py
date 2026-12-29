"""Build the portable art comparison. Numeric solve must be supplied separately."""
import sys,bpy,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from look import *
from review import device
from mathutils import Quaternion
def smooth_mesh(ob):
    sub=ob.modifiers.new('Skin | smooth','SUBSURF')
    sub.levels=2;sub.render_levels=2
    sub.show_only_control_edges=True
def putkey(ob,title,arr):
    k=ob.shape_key_add(name=title,from_mix=False)
    k.data.foreach_set('co',np.asarray(arr,dtype='f').ravel())
    return k
def make_morph(n,m,mat):
    rest,*ks=shapes(n,m)
    ob=as_mesh('A | Морфы',rest,face_list(n,m))
    put_rest(ob,rest,True)
    ob.data.materials.append(mat)
    ob.shape_key_add(name='Basis')
    for i,(sh,title) in enumerate(zip(ks,['Набор давления','Перехват','Сжатие'])):
        key=putkey(ob,title,sh)
        setkeys(key,'value',[(f+1,mix_at(f)[i]) for f in range(END+1)])
    anime_linear(ob.data.shape_keys)
    smooth_mesh(ob)
    ob['Technique']='Relative shape keys on an unchanged, closed sheet.'
    return ob
def make_pressure(ar,n,m,mat):
    # Store every sampled position as a seekable absolute key. No runtime files.
    solve=ar['xyz']
    ob=as_mesh('B | Cloth · запись',solve[0],face_list(n,m))
    put_rest(ob,surface(n,m),True)
    ob.data.materials.append(mat)
    ob.shape_key_add(name='Basis')
    keys=ob.data.shape_keys
    keys.use_relative=False
    for f in range(1,len(solve)):
        key=putkey(ob,'Frame %03d'%(f+1),solve[f])
        key.interpolation='KEY_LINEAR'
    keys.key_blocks[0].interpolation='KEY_LINEAR'
    times=[k.frame for k in keys.key_blocks]
    assert len(times)==END+1 and min(np.diff(times))>9.9
    setkeys(keys,'eval_time',[(f+1,t) for f,t in enumerate(times)])
    anime_linear(keys)
    smooth_mesh(ob)
    ob['Technique']='Captured Blender Cloth pressure simulation. Unsmoothed input sampled at 60 Hz. See Pressure-driver.blend.'
    return ob

def lamp(name,eye,energy,colour,angle):
    lt=bpy.data.lights.new(name,'SUN')
    lt.energy=energy;lt.angle=angle
    lt.color=colour
    ob=bpy.data.objects.new(name,lt)
    bpy.context.collection.objects.link(ob)
    ob.rotation_euler=(-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    ob.location=eye
def setcam(s,eye,target,width):
    rot=Vector(eye).to_track_quat('Z','Y')
    cam=bpy.data.cameras.new('Bellows | 01')
    s.camera=bpy.data.objects.new('Camera | 01',cam)
    bpy.context.collection.objects.link(s.camera)
    s.camera.location=Vector(target)+Vector(eye).normalized()*4
    s.camera.rotation_euler=rot.to_euler()
    cam.type='ORTHO'; cam.ortho_scale=width
    return rot@Vector((1,0,0))
def setup(s):
    device(s)
    s.render.fps=FPS
    s.frame_start=1;s.frame_end=END+1
    s.render.resolution_percentage=100
    s.render.resolution_x=2400
    s.render.resolution_y=920
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    s.render.image_settings.compression=15
    s.render.film_transparent=True
    s.render.use_persistent_data=True
    s.cycles.samples=12;s.cycles.max_bounces=3
    s.cycles.diffuse_bounces=2
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPTIX'
    s.cycles.use_adaptive_sampling=False
    s.cycles.use_animated_seed=False
    s.cycles.seed=185
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new("Atrium")
    w.color=(.31,.29,.315);s.world=w
    lamp('Large softbox',(-1.6,-2.3,3.8),5.9,(1.,.864,.79),.58)
    lamp('Edge light',(1.2,2.4,1.3),5.4,(1.,.81,.61),.65)
    lamp('Cool fill',(2.4,-1.7,-.5),1.5,(.63,.8,1.),.66)
    lamp('Under bounce',(-2.2,-.8,-1.),.52,(1.,.6,.41),.95)
    return setcam(s,.12*D+V+.48*U,.20*D,2.72)
def build(root,trial):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Плевун | Механика мешка'
    right=setup(s)
    ar=np.load(root/trial/'solution.npz')
    n,m=int(ar['n']),int(ar['m'])
    mat=palette()
    a=make_morph(n,m,mat[0])
    b=make_pressure(ar,n,m,mat[0])
    for ob,sign in [(a,-1),(b,1)]:
        grp=bpy.data.collections.new(ob.name)
        s.collection.children.link(grp)
        for obj in [ob,*fixed_parts(mat)]:
            obj.location=right*(sign*.68)
            obj['Panel']='A' if sign==-1 else 'B'
            grp.objects.link(obj)
            s.collection.objects.unlink(obj)
    for f,title in [(0,'Покой'),(38,'Вдох'),(76,'Наполнение'),(138,'Натяжение'),(153,'Выброс'),(168,'Сжатие'),(186,'Возврат'),(252,'Покой')]:
        s.timeline_markers.new(title,frame=1+f)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.type='SOLID'
            space.shading.color_type='MATERIAL'
            space.shading.studio_light='paint.sl'
            space.overlay.show_overlays=False
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=8.
    txt=bpy.data.texts.new('О пробе')
    txt.write("""Плевун 1,40 м · одна камера, два способа деформации · 60 кадров/с
Слева три относительные формы. Справа запись расчёта Blender Cloth по кадрам.
Начало выстрела 154, сжатие 169, восстановление 187. Пробел для просмотра.
Чтобы просмотреть результат расчёта, внешние файлы не нужны.
В отдельной сцене Pressure-driver.blend есть исходный модификатор физики.
Первые 36 кадров той сцены прогревают расчёт. Мера сцены решателя 0,5 м/ед.
Козырёк, обрезок ствола и материал — для сравнения. Модель целой твари не включена.
""")
    bpy.context.view_layer.objects.active=a
    a.select_set(True)
    s.frame_set(1)
    s.render.filepath='//frames/pair-'
    return s
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    root=Path(args[0]);s=build(root,args[1])
    target=root/args[2]
    target.mkdir(exist_ok=False)
    bpy.ops.wm.save_as_mainfile(filepath=str(target/'Bellows.blend'),compress=True)
    if 'preview' in args:
        s.render.resolution_percentage=56
        for f in [174,145,1]:
            s.frame_set(f)
            s.render.filepath=str(target/('test%03d.png'%f))
            bpy.ops.render.render(write_still=True)
