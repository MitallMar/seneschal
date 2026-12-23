"""Five solids for four parts. Dimensions normalized to about one unit in height."""
import bpy,bmesh
from math import sin,cos,pi
from pathlib import Path
out=Path('outputs/pack01').resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
parts=bpy.data.collections.new('01 · Детали')
sc.collection.children.link(parts)
def shape(name,v,f,bevel):
    m=bpy.data.meshes.new(name)
    m.from_pydata(v,[],f)
    bm=bmesh.new();bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(m);bm.free()
    o=bpy.data.objects.new(name,m);parts.objects.link(o)
    mod=o.modifiers.new('Радиус','BEVEL');mod.width=bevel;mod.segments=5
    mod.limit_method='ANGLE';mod.angle_limit=.5
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.modifier_apply(modifier=mod.name)
def loft(name,sections,bevel):
    v=[p for ring in sections for p in ring]
    n=len(sections[0])
    faces=[list(range(n)),list(range(len(v)-n,len(v)))]
    for j in range(len(sections)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            faces.append([a,b,b+n,a+n])
    shape(name,v,faces,bevel)
loft('Корпус', [[(a*w,b*.20-.08,z) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                 for z,w in [(-.47,.422),(.422,.396)]],.073)
# A single plain overhanging flap, rounded lower corners, no clasp.
outline=[(-.411,.46),(.411,.46),(.411,.114),(.40,.053),(.366,.002),(.30,-.032),(.18,-.052),
         (0,-.06),(-.18,-.052),(-.30,-.032),(-.366,.002),(-.40,.053),(-.411,.114)]
loft('Клапан',[[(x,y,z) for x,z in outline] for y in [-.321,-.215]],.019)
loft('Верх клапана',[[(a*.411,b*.17-.12,z) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                       for z in [.378,.46]],.033)
for side in [-1,1]:
    rings=[]
    for i in range(41):
        a=pi*i/40
        rings.append([(side*(.183+.045*i/40)+s*.052,.09+(.225+t*.019)*sin(a),(.348+t*.019)*cos(a))
                      for s,t in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    loft('Лямка '+str(side),rings,.008)

for ob in list(parts.objects):
    c=ob.copy();c.data=ob.data.copy();sc.collection.objects.link(c);c.select_set(True)
parts.hide_viewport=parts.hide_render=True
bpy.context.view_layer.objects.active=c
bpy.ops.object.join()
c.name='Ранец · основа'
c.data.remesh_voxel_size=.0032
bpy.ops.object.voxel_remesh()
m=c.modifiers.new('Переходы','SMOOTH');m.factor=.65;m.iterations=3
bpy.ops.object.modifier_apply(modifier=m.name)
m=c.modifiers.new('Сетка','DECIMATE');m.ratio=min(1,16000/len(c.data.polygons))
bpy.ops.object.modifier_apply(modifier=m.name)
bpy.ops.object.shade_smooth()
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_distance=1.6
            area.spaces.active.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Pack.blend'))
bpy.ops.wm.open_mainfile(filepath=str(out/'Pack.blend'))
obj,=[o for o in bpy.context.visible_objects if o.type=='MESH']
assert len(bpy.data.collections['01 · Детали'].objects)==5 and obj.select_get()
bpy.ops.export_scene.gltf(filepath=str(out/'base.glb'),use_selection=True,export_format='GLB',export_materials='NONE')
