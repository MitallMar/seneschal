"""Transparent studio plates from the actual delivered GLBs, no icon textures."""
import bpy,math,sys
from mathutils import Vector as V,Matrix as M
from pathlib import Path
art=Path("C:/Polyana/Dolya/art/Gear26")
out=art/'studio'
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=True
sc.cycles.max_bounces=4
sc.render.resolution_percentage=100
sc.render.threads_mode='FIXED';sc.render.threads=2
sc.world=bpy.data.worlds.new("Stone")
sc.world.color=(.35,.385,.43)
sc.view_settings.view_transform="AgX"
sc.view_settings.look="AgX - Medium High Contrast"
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.render.film_transparent=True
def lamp(p,e,sz,col):
    l=bpy.data.lights.new("Softbox","AREA");l.energy=e;l.shape='DISK';l.size=sz;l.color=col
    ob=bpy.data.objects.new("L",l)
    sc.collection.objects.link(ob)
    ob.location=p;ob.rotation_euler=(-V(p)).to_track_quat('-Z','Y').to_euler()
lamp((-2.35,-3,2.95),244,2.15,(1.,.876,.72))
lamp((2.3,-1.7,1.3),95,2.2,(.71,.85,1.))
lamp((.42,1.85,2.15),266,1.8,(1.,.89,.71))
lamp((-2.2,-1,-1.25),44,1.1,(1.,.775,.61))
c=bpy.data.cameras.new("Study");o=bpy.data.objects.new("Camera",c)
sc.collection.objects.link(o);sc.camera=o;c.type='ORTHO'
sc.camera.location=(0,-6,0)
sc.camera.rotation_euler=(math.pi/2,0,0)
def rot(d,k):return M.Rotation(math.radians(d),4,k)
def shot(n,file,az,el,turn,w=640,h=640):
    bpy.ops.import_scene.gltf(filepath=str(file))
    objs=[x for x in sc.objects if x.type=='MESH']
    assert objs
    ms=[(x,rot(turn,'Y')@rot(-el,'X')@rot(az,'Z')@x.matrix_world) for x in objs]
    pts=[mx@v.co for x,mx in ms for v in x.data.vertices]
    a=V([min(t[i] for t in pts) for i in range(3)])
    b=V([max(t[i] for t in pts) for i in range(3)])
    cy=(a+b)*.5
    for x,mx in ms:
        x.parent=None
        x.matrix_world=M.Translation(-cy)@mx
    sc.camera.data.ortho_scale=max((b.x-a.x)/w,(b.z-a.z)/h)*max(w,h)*1.10
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.filepath=str(out/(n+'.png'))
    bpy.ops.render.render(write_still=True)
    for x in list(sc.objects):
        if x.type in ('MESH','EMPTY'):bpy.data.objects.remove(x,do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
for suf in ('','_lod'):
    for path,id,az,el,turn in [('arms','E02',-7,-3,46),('arms','E11',-4,-2,0),
            ('tailor','E37_display',-5,-8,0),('leather','E21',198,-10,0),('leather','EQ34',159,-12,0)]:
        shot(id.split('_')[0]+suf,art/path/(id+suf+'.glb'),az,el,turn)
for n,yaw in [('hero',-6),('reverse',153)]:
    shot(n,art/'scene/team.glb',yaw,-8,0,1080,1320)
