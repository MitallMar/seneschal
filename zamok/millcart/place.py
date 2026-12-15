"""Executed in an isolated Blender editor by place_mcp.py."""
import bpy as b
from pathlib import Path
from mathutils import Vector, Matrix, Euler
from math import atan, radians
from mathutils.bvhtree import BVHTree
D,S=b.data,b.context.scene
out=Path(D.filepath).parent
assert Path(D.filepath).name=='BedzinBase.blend' and S.unit_settings.scale_length==1
assert b.context.mode=='OBJECT' and not D.collections.get('MillCart | Complete')
with D.libraries.load(str(out/'MillCart.blend')) as (src,dst):
    dst.collections=['MillCart | Complete']
root=dst.collections[0]
S.collection.children.link(root)
rig=D.objects.new('MillCart | Axle',None);root.objects.link(rig);rig.empty_display_size=.11
pieces=[o for o in root.all_objects if o.type=='MESH']
for obj in pieces:
    if obj.parent is None:obj.parent=rig
ground=next(o for o in S.objects if 'Следы и вытоптанная земля' in o.name)
dg=b.context.evaluated_depsgraph_get()
iv=ground.matrix_world.inverted()
def height(pt):
    hit,loc,n,i=ground.ray_cast(iv@(pt+Vector((0,0,1.8))),iv.to_3x3()@Vector((0,0,-1)),distance=4,depsgraph=dg)
    assert hit
    return (ground.matrix_world@loc).z
def tree(obj):
    m=obj.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in obj.data.vertices],[tuple(f.vertices) for f in obj.data.polygons])
obstacles=[tree(S.objects[k]) for k in ('M03.04 Навес для телег','M03.Коновязь')]
for shift in (0,.055,.11,.165):
    base=Matrix.Translation((-375.2761,-589.0587,-15.181))@Matrix.Rotation(radians(124),4,'Z')@Matrix.Translation((shift,0,0))
    def h(x,y):return height(base@Vector((x,y,0)))
    z1,z2=h(-.741,0),h(.741,0)
    z=(z1+z2)*.5
    sy=((h(-.464,-1.43)+h(.464,-1.43))*.5-z)/-1.43
    pos=base.translation.copy();pos.z=z-.009
    rig.location=pos;rig.rotation_euler=Euler((atan(sy),-atan((z2-z1)/1.482),radians(124)))
    b.context.view_layer.update()
    hits=[obj.name for obj in pieces if any(o.overlap(tree(obj)) for o in obstacles)]
    if not hits:break
assert not hits,hits
M=rig.matrix_world.copy()
for x,y in [(-.741,0),(.741,0),(-.464,-1.43),(.464,-1.43)]:
    q=M@Vector((x,y,0));print('ground clearance mm',x,y,round((q.z-height(q))*1000,2))
for o in S.objects:
    if o.name.startswith('M03.Рост'):o.hide_render=True;o.hide_set(True)
def camera(name,eye,target,lens,distance=None):
    data=D.cameras.new(name);cam=D.objects.new(name,data)
    S.collection.objects.link(cam);data.lens=lens;data.clip_start=.035;data.clip_end=1600
    a,t=Vector(eye),Vector(target)
    if distance:a=t+(a-t).normalized()*distance
    cam.location=M@a;cam.rotation_euler=(M@t-cam.location).to_track_quat('-Z','Y').to_euler()
    return cam
camera('Mill | Yard',(4.01,9.12,1.93),(0,-.33,1.42),55,10)
camera('Mill | Wheat',(.27,1.67,1.79),(-.13,.53,.927),30,1)
camera('Mill | Spokes',(2.43,.88,1.14),(.48,-.17,.68),43)
S.camera=camera('Mill | Cart',(3.61,3.55,2.18),(0,-.49,.806),41)
S.render.resolution_x=1800;S.render.resolution_y=1200;S.render.resolution_percentage=100
S.render.use_border=False;S.render.use_crop_to_border=False;S.render.use_compositing=False;S.render.use_sequencer=False
S.render.image_settings.file_format='PNG';S.cycles.samples=24;S.cycles.use_denoising=True
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.camera=S.camera;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=0
        sp.region_3d.view_location=M@Vector((0,0,1));sp.region_3d.view_distance=5;sp.overlay.show_overlays=False
print('POSE',list(rig.location),list(rig.rotation_euler),len(pieces))
assert len(pieces)==41
path=out/'Bedzin_Mill_v14_Cart.blend'
assert path.parent==out and not path.is_symlink()
b.context.preferences.filepaths.save_version=0
assert 'FINISHED' in b.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
