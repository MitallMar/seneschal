"""Бендзин. Местные X вниз по ручью, Y на левый берег, Z от воды у оси."""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector as V, Matrix as M
s=bpy.context.scene
path=Path(bpy.data.filepath)
assert path.name in ('Bedzin mill v01.blend','Bedzin mill v01 base.blend','Bedzin mill v02.blend','Bedzin mill v03.blend','Bedzin mill v04.blend','Bedzin mill v05.blend','Bedzin mill v06.blend','Bedzin mill v07.blend','Bedzin mill v08.blend','Bedzin mill v09.blend','Bedzin mill v10.blend','Bedzin mill v11.blend') and s.unit_settings.scale_length==1
daylight=path.name=='Bedzin mill v02.blend'
out=path.parent/('Mill-v11' if path.stem.endswith('v11') else 'Mill-v10' if path.stem.endswith('v10') else 'Mill-v09' if path.stem.endswith('v09') else 'Mill-v08' if path.stem.endswith('v08') else 'Mill-v07' if path.stem.endswith('v07') else 'Mill-v06' if path.stem.endswith('v06') else 'Mill-v05' if path.stem.endswith('v05') else 'Mill-v04' if path.stem.endswith('v04') else 'Mill-v03' if path.stem.endswith('v03') else 'Mill-v02' if daylight else 'Mill-v01')
out.mkdir(exist_ok=True)
a=math.radians(-48)
X=V((math.cos(a),math.sin(a),0))
Y=V((-X.y,X.x,0))
Z=V((0,0,1))
mark=V((-392.791,-600.881,0))
O=mark+X*6+Y*3.48-Z*17.36
def world(x,y,z):
    return O+X*x+Y*y+Z*z
def hit(x,y,name='valley_land'):
    o=s.objects[name]
    mat=o.matrix_world
    h=o.ray_cast(mat.inverted()@world(x,y,60),mat.inverted().to_3x3()@(-Z))
    if h[0]:return (mat@h[1]).z-O.z
def survey():
    for x in (-16,-12,-10,-8,-6,-4,-2,0,2,4,6,8):
        def fmt(h):return '-' if h is None else '%.2f'%h
        print('SITE',x,'water',fmt(hit(x,0,'valley_brook')),'land y -2..13',*[fmt(hit(x,j)) for j in range(-2,14)],'road',[(j,fmt(hit(x,j,'valley_roads'))) for j in range(-4,20) if hit(x,j,'valley_roads')!=None],flush=True)
    for o in bpy.data.collections['veg_protos'].all_objects[:20]:print('PLANT',o.name)
    print('flora',[(c.name,len(c.objects)) for c in bpy.data.collections if c.library][:90],flush=True)
def camera(name,eye,target,lens,ortho=0):
    data=bpy.data.cameras.new(name)
    ob=bpy.data.objects.new(name,data)
    s.collection.objects.link(ob)
    ob.location=world(*eye)
    ob.rotation_euler=(world(*target)-ob.location).to_track_quat('-Z','Y').to_euler()
    data.clip_end=3500
    data.lens=lens
    if ortho:
        data.type='ORTHO'
        data.ortho_scale=ortho
        ob.rotation_euler=(0,0,a)
    return ob
def cameras():
    camera('M01.water',(11.45,-16,4.28),(1.4,2.3,3.46),38.5)
    camera('M01.plan',(0,2.95,35),(0,2.95,0),45,26)
    camera('M01.axle',(4.5,-7.8,2.48),(-.32,0,1.99),38)
    camera('M01.castle',(.33,-16,4.26),(.72,2.3,3.69),36)
    camera('M01.reach',(16,-13,4.3),(2.3,2.6,3.89),35)
    camera('M01.motion',(3.53,-6.84,2.4),(-.32,0,2.02),35)
    s.camera=s.objects['M01.water']
def setup():
    s.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU'
    s.cycles.use_denoising=True
    s.cycles.max_bounces=5
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.055
    s.render.use_persistent_data=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.render.resolution_percentage=100
    s.render.use_border=False
    s.render.film_transparent=False
    s.render.use_compositing=False
def render(name,prefix,w,h,samples):
    s.camera=s.objects['M01.'+name]
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.cycles.samples=samples
    s.render.filepath=str(out/(prefix+name+'.png'))
    print('SHOT',s.render.filepath,flush=True)
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    survey()
    cameras()
    setup()
    for n in ('water','plan','castle'):render(n,'site-',1200,800,6)
