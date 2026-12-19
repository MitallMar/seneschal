"""Assemble the eight local P2 FBX files in Blender without touching the imported meshes or calling Tripo."""
from pathlib import Path
import bpy,sys,math,json
from mathutils import Matrix,Vector
base=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='Примерка · тела P2'
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1.0
bpy.context.preferences.filepaths.save_version=0
order=['human_m','human_f','saive_m','saive_f','orc_m','orc_f','tull_m','tull_f']
folk=['Люди','Сайвэ','Орки','Туллы']
heights=[1.81,1.705,2.015,1.876,2.04,1.927,1.315,1.252]
groups=[]
for j,title in enumerate(folk):
    c=bpy.data.collections.new(f'{j+1:02d} · {title}')
    sc.collection.children.link(c)
    groups.append(c)
for i,n in enumerate(order):
    src=base/'Models'/(n+'_p2.fbx')
    report=json.loads((base/'Reports'/(n+'_p2.json')).read_text(encoding="utf-8"))
    before=set(bpy.data.objects)
    assert 'FINISHED' in bpy.ops.import_scene.fbx(filepath=str(src),use_anim=False,use_image_search=False)
    bpy.context.view_layer.update()
    current=list(set(bpy.data.objects)-before)
    objs=[o for o in current if o.type=='MESH']
    assert len(objs)==1 and len(current)==1,(n,len(objs),len(current))
    body=objs[0]
    body.name=n
    body.data.name=n+'_P2'
    body['source_asset']=src.name
    body['study_height_m']=heights[i]
    group=groups[i//2]
    for c in list(body.users_collection):c.objects.unlink(body)
    group.objects.link(body)
    for slot in body.material_slots:
        m=slot.material;m.name=n+'_skin'
        nodes=m.node_tree.nodes
        bs=next(t for t in nodes if t.type=='BSDF_PRINCIPLED')
        assert bs.inputs['Base Color'].is_linked
        base_tex=bs.inputs['Base Color'].links[0].from_node
        assert base_tex.image.size[0]==4096
        for t in nodes:
            if t.type=='TEX_IMAGE':
                im=t.image
                usage='albedo' if t==base_tex else 'data'
                if t.outputs['Color'].is_linked:
                    ln=t.outputs['Color'].links[0]
                    if ln.to_node.type=='NORMAL_MAP':usage='normal'
                    elif ln.to_socket.name=='Metallic':usage='metallic'
                    elif ln.to_socket.name=='Roughness':usage='roughness'
                im.name=n+'_'+usage
                if not im.packed_file:im.pack()
                assert im.packed_file
                im.filepath_raw='//maps/'+im.name+('.jpg' if im.file_format=='JPEG' else '.png')
            t.select=t==base_tex
        nodes.active=base_tex
    m=Matrix.Rotation(-math.pi*.5,4,'Z')@body.matrix_world
    corners=[m@Vector(v) for v in body.bound_box]
    lo=Vector([min(p[k] for p in corners) for k in range(3)])
    hi=Vector([max(p[k] for p in corners) for k in range(3)])
    mid=(hi+lo)/2.
    s=heights[i]/(hi.z-lo.z)
    offset=Vector(((i-3.5)*1.48,0,0))
    foot=Vector((mid.x,mid.y,lo.z))
    body.matrix_world=Matrix.Translation(offset)@Matrix.Scale(s,4)@Matrix.Translation(-foot)@m
    assert sum(len(f.vertices)==4 for f in body.data.polygons)==report['parts'][0]['quads']
bpy.context.view_layer.update()
lights=bpy.data.collections.new('Свет и камера')
sc.collection.children.link(lights)
def aim(data,pos):
    o=bpy.data.objects.new(data.name,data)
    lights.objects.link(o)
    o.location=pos;o.rotation_euler=(Vector((0,0,1.02))-o.location).to_track_quat('-Z','Y').to_euler()
    return o
cam=bpy.data.cameras.new('Восемь фигур')
cam.type='ORTHO';cam.ortho_scale=12.4
sc.camera=aim(cam,(0,-15,1.63))
sc.render.resolution_x=2600;sc.render.resolution_y=602;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new("Серо-зелёный фон")
sc.world.color=(.055,.065,.069)
for name,pos,energy,size,col in [('Мягкий свет',(-1,-5,6),750,9,(1,.91,.84)),('Заполнение',(4,-4,2),450,7,(.78,.85,1)),('Контровой',(-1,4,4),720,8,(.94,.97,1))]:
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.energy=energy;lamp.size=size;lamp.color=col
    aim(lamp,pos)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=bpy.data.objects[order[0]]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.overlay.show_overlays=False
        sp.shading.type='SOLID';sp.shading.color_type='TEXTURE'
        sp.shading.light='STUDIO'
        region=sp.region_3d
        region.view_location=(0,0,1.)
        region.view_rotation=(Vector((0,0,1.))-Vector((0,-15,1.66))).to_track_quat('-Z','Y')
        region.view_distance=9.6
        region.view_perspective='ORTHO'
dst=base/'Bodies_P2.blend'
assert not dst.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
print('ASSEMBLED',len(order),len(bpy.data.images))
