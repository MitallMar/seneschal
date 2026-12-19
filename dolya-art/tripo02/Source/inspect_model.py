"""Read-only inventory and clay previews in an empty Blender. Never saves over an import."""
import sys,json,bpy,numpy as np
from mathutils import Vector
from math import sin,cos,radians
from pathlib import Path
src,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
if src.suffix=='.glb':
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(src),import_pack_images=False)
elif src.suffix=='.fbx':
    assert 'FINISHED' in bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False)
else:raise ValueError(src)
bpy.context.view_layer.update()
objects=[o for o in sc.objects if o.type=='MESH']
assert objects
report=[];corners=[]
for o in objects:
    me=o.data
    coords=np.empty(len(me.vertices)*3,dtype=np.float32)
    me.vertices.foreach_get('co',coords)
    assert np.isfinite(coords).all()
    n=np.empty(len(me.polygons),dtype=np.int32)
    me.polygons.foreach_get('loop_total',n)
    e=np.empty(len(me.loops),dtype=np.int32)
    me.loops.foreach_get('edge_index',e)
    counts=np.bincount(e,minlength=len(me.edges))
    corners.extend([o.matrix_world@Vector(p) for p in o.bound_box])
    info=dict(name=o.name,v=len(me.vertices),faces=len(n),triangles=int(n.sum()-2*len(n)),quads=int((n==4).sum()),boundary=int((counts==1).sum()),multi=int((counts>2).sum()),uv=len(me.uv_layers),materials=len(me.materials),dims=[round(d,4) for d in o.dimensions])
    report.append(info)
    print('MESH',info)
lo=Vector([min(p[k] for p in corners) for k in range(3)])
hi=Vector([max(p[k] for p in corners) for k in range(3)])
print("BOUNDS",lo,hi)
(out/(src.stem+'.json')).write_text(json.dumps(dict(meshes=report,lo=list(lo),hi=list(hi)),indent=2))
if 'data' in sys.argv:sys.exit()
cam=bpy.data.objects.new('Inspection',bpy.data.cameras.new('Inspection'))
sc.collection.objects.link(cam);sc.camera=cam
cam.data.type='ORTHO'
sc.render.engine='BLENDER_WORKBENCH'
sc.display.shading.light='STUDIO'
sc.display.shading.color_type='SINGLE'
sc.display.shading.single_color=(.66,.61,.52)
sc.display.shading.show_cavity=True
sc.display.shading.cavity_type='WORLD'
sc.display.shading.cavity_ridge_factor=1.1
sc.display.shading.cavity_valley_factor=1.35
sc.display.matcap_ssao_distance=.017*(hi.z-lo.z)
sc.display.render_aa='8'
sc.world=bpy.data.worlds.new("Grey")
sc.world.color=(.055,.065,.078)
sc.render.image_settings.file_format='PNG'
sc.render.resolution_percentage=100
s=max(hi-lo)
def shot(name,yaw,center,scale,w,h):
    theta=radians(yaw+(90 if hi.y-lo.y>hi.x-lo.x else 0))
    cam.location=center+Vector((sin(theta),-cos(theta),.01))*3*s
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale
    cam.data.clip_start=.0005*s;cam.data.clip_end=s*10
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.filepath=str(out/(src.stem+'_'+name+'.png'))
    bpy.ops.render.render(write_still=True)
center=(lo+hi)*.5
shot('front',0,center,s*1.1,900,1200)
if 'more' in sys.argv:
    shot('back',161,center,s*1.1,900,1200)
    shot('face',24,Vector((center.x,center.y,hi.z-.081*s)),.238*s,900,800)
    shot('side',90,center,s*1.1,900,1200)
    axis=Vector((0,-1,0)) if hi.y-lo.y>hi.x-lo.x else Vector((-1,0,0))
    shot('hands',-50,center+axis*(max(hi.x-lo.x,hi.y-lo.y)*.442)-Vector((0,0,s*.035)),.203*s,840,840)
if 'parts' in sys.argv:
    sc.display.shading.color_type='RANDOM'
    shot('parts',22,center,s*1.1,900,1200)
    shot('partsBack',159,center,s*1.1,900,1200)
    sc.display.shading.color_type='SINGLE'
    for m in objects:m.hide_render=True
    for i,m in enumerate(objects):
        box=[m.matrix_world@Vector(p) for p in m.bound_box]
        ctr=sum(box,Vector())/8
        m.hide_render=False
        for angle,label in [(25,'a'),(158,'b')]:
            shot('p%02d'%i+label,angle,ctr,max(m.dimensions)*1.25,680,680)
        m.hide_render=True
if 'garment' in sys.argv:
    shot('three',28,center,s*1.25,1000,1000)
    shot('lining',178,center,s*1.24,1000,1000)
    for o in objects:o.hide_render=False
    for side in (-1,1):
        cam.location=center+Vector((s,0,side*3*s))
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=s*1.17
        sc.render.resolution_x=1000;sc.render.resolution_y=820
        sc.render.filepath=str(out/(src.stem+('_top' if side>0 else '_bottom')+'.png'))
        bpy.ops.render.render(write_still=True)
if 'remove' in sys.argv:
    for o in objects:o.hide_render=o.name=='tripo_part_0'
    shot('unloaded',181,center,s*1.1,900,1200)
    for o in objects:o.hide_render=o.name not in {'tripo_part_'+str(i) for i in (1,7,8,9,10,13,14)}
    shot('jacket',12,center+Vector((0,0,s*.14)),s*.69,900,900)
    shot('jacket_back',172,center+Vector((0,0,s*.14)),s*.69,900,900)
