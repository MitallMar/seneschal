"""Bereg. Editable solids plus one closed input for Comfy, no texture conditioning from materials."""
from pathlib import Path
import bpy,bmesh,math
from math import sin,cos,pi
out=Path('outputs/spade01').resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
parts=bpy.data.collections.new('01 · Детали')
sc.collection.children.link(parts)
def make(name,v,f):
    m=bpy.data.meshes.new(name)
    m.from_pydata(v,[],f)
    bm=bmesh.new();bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(m);bm.free()
    ob=bpy.data.objects.new(name,m);parts.objects.link(ob)
    return ob

# One dished sheet. Horizontal curvature flattens into the pentagonal cutting edge.
nx,nz=64,64
v=[];f=[]
def idx(i,j,s):return (s*(nz+1)+j)*(nx+1)+i
for s in range(2):
    for j in range(nz+1):
        for i in range(nx+1):
            u=i*2/nx-1
            t=j/nz
            z=-.112-t*(.381-.117*abs(u))
            h=(-.112-z)/.381
            lip=(.021*u*u+.021*u**10)*(1-t**4)
            depth=.013+.025*h-.126*h*h-lip
            v.append((.166*u,depth+(s-.5)*(.012-.004*t**6),z))
            if i*j:
                a=idx(i-1,j-1,s)
                f.append([a,a+1,a+nx+2,a+nx+1])
rim=[(i,0) for i in range(nx)]+[(nx,j) for j in range(nz)]+[(i,nz) for i in range(nx,0,-1)]+[(0,j) for j in range(nz,0,-1)]
for (i,j),(k,l) in zip(rim,rim[1:]+rim[:1]):
    f.append([idx(i,j,0),idx(k,l,0),idx(k,l,1),idx(i,j,1)])
make('Полотно · одна чаша',v,f)
def lathe(name,rows,horizontal=False):
    v=[];f=[];n=48
    for j,(z,r,y) in enumerate(rows):
        for i in range(n):
            a=2*pi*i/n
            v.append((z,y+r*cos(a),.440+r*sin(a)) if horizontal else (r*cos(a),y+r*sin(a),z))
            if j:
                p=(j-1)*n+i;q=(j-1)*n+(i+1)%n
                f.append([p,q,q+n,p+n])
    f.extend([list(range(n)),list(range(len(v)-n,len(v)))])
    make(name,v,f)
lathe('Втулка · усиление спинки',[(-.299,.004,-.004),(-.272,.020,.001),(-.228,.035,.005),(-.165,.043,.005),(-.119,.043,0),(-.096,.037,0),(-.063,.037,0)])
lathe('Черенок',[(-.08,.036,0),(.01,.036,0),(.11,.033,0),(.27,.035,0),(.355,.036,0),(.403,.041,0),(.44,.041,0)])
for z,name in [(-.06,'Обойма втулки'),(.291,'Обойма черенка')]:
    lathe(name,[(z+d,r,0) for d,r in [(-.026,.041),(-.023,.045),(.023,.045),(.026,.041)]])
lathe('Т-образная поперечина',[(x,r,0) for x,r in [(-.171,.036),(-.166,.044),(-.153,.044),(-.104,.040),(-.052,.042),(0,.045),(.052,.042),(.104,.040),(.153,.044),(.166,.044),(.171,.036)]],True)
for ob in list(parts.objects):
    c=ob.copy();c.data=ob.data.copy();sc.collection.objects.link(c);c.select_set(True)
parts.hide_viewport=parts.hide_render=True
bpy.context.view_layer.objects.active=c
bpy.ops.object.join()
c.name='Берег · основа'
c.data.remesh_voxel_size=.00175
bpy.ops.object.voxel_remesh()
m=c.modifiers.new('Переходы','SMOOTH');m.factor=.65;m.iterations=3
bpy.ops.object.modifier_apply(modifier=m.name)
m=c.modifiers.new('Сетка','DECIMATE');m.ratio=min(1,42000/len(c.data.polygons))
bpy.ops.object.modifier_apply(modifier=m.name)
bpy.ops.object.shade_smooth()
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_distance=1.6
            area.spaces.active.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Bereg.blend'))
bpy.ops.wm.open_mainfile(filepath=str(out/'Bereg.blend'))
obj,=[o for o in bpy.context.visible_objects if o.type=='MESH']
assert len(bpy.data.collections['01 · Детали'].objects)==6 and obj.select_get()
bpy.ops.export_scene.gltf(filepath=str(out/'base.glb'),use_selection=True,export_format='GLB',export_materials='NONE')
