"""Blender 5.2.1 / clean isolated scene for the closed-shell study."""
from pathlib import Path
import hashlib
import bpy
import sys
import json
import numpy as np
from mathutils import Vector

mode,folder,log=sys.argv[sys.argv.index('--')+1:]
root=Path(folder)
src=root/'Trident.glb'
dest=root/'Trident.blend'
sha=hashlib.sha256(src.read_bytes()).hexdigest()
assert sha=='190dc0311cd5db64f87d6208ffb28ebd6fcf0d07f2a4c43a1465bc2a482b31dd'
if mode=='build':
    assert not dest.exists()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Трезубец · закрытые надкрылья'
    s.unit_settings.system='METRIC'
    s.unit_settings.length_unit='CENTIMETERS'
    assert bpy.ops.import_scene.gltf(filepath=str(src),import_pack_images=True,merge_vertices=True)=={'FINISHED'}
    ob,=[o for o in s.objects if o.type=='MESH']
    ob.name='Трезубец · проба 03'
    ob.data.name='Trident03'
    bpy.context.view_layer.update()
    centre=sum((ob.matrix_world@Vector(c) for c in ob.bound_box),Vector())/8
    scale=.55/ob.dimensions.y
    ob.location=(ob.location-centre)*scale+Vector((0,0,ob.dimensions.z*scale/2))
    ob.scale*=scale
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bpy.context.view_layer.update()
    centre=sum((ob.matrix_world@Vector(c) for c in ob.bound_box),Vector())/8
    ob['SourceSHA256']=sha
    ob['Мерка']='55 см по продольному габариту в этой сцене'
    mat=ob.active_material
    images=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE']
    assert len({n.image.name for n in images})==3
    for node in images:
        if node.image.colorspace_settings.name=='sRGB':mat.node_tree.nodes.active=node
        if not node.image.packed_file:node.image.pack()
    s.view_settings.view_transform='Standard'
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type!='VIEW_3D':continue
            v=a.spaces.active
            v.overlay.show_overlays=False
            v.shading.type='SOLID'
            v.shading.light='STUDIO'
            v.shading.studio_light='paint.sl'
            v.shading.color_type='TEXTURE'
            v.shading.show_object_outline=False
            v.region_3d.view_distance=.97
            v.region_3d.view_perspective='ORTHO'
            v.region_3d.view_location=centre
            v.region_3d.view_rotation=Vector((-.69,1,-.58)).to_track_quat('-Z','Y')
    notes=bpy.data.texts.new('О модели')
    notes.write('Проба замкнутой формы. В Blender длина 55 см условная. Ось вперёд −Y, вверх +Z. '
                'После Pixal3D на копии убраны дубли лап и брюшных крючков, закрыты три участка снизу. '
                'Цвет вставок уточняется атрибутом Color в материале. Для осмотра используйте предпросмотр материала. '
                'Шов панциря виден на форме. Створки, лапы и жало пока составляют одно целое с корпусом. Крыльев и скелета нет.')
    bpy.context.preferences.filepaths.save_version=0
    assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)=={'FINISHED'}
elif mode=='read':
    assert Path(bpy.data.filepath).samefile(dest)
    ob,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert ob.get('SourceSHA256')==sha
    m=ob.data
    m.calc_loop_triangles()
    assert len(m.loop_triangles)==229950 and abs(ob.dimensions.y-.55)<1.e-6
    assert len(m.color_attributes)==1 and len(m.uv_layers)==1
    images=[im for im in bpy.data.images if im.packed_file]
    assert len(images)==3 and all(tuple(im.size)==(2048,2048) for im in images)
    p=np.empty((len(m.vertices),3),np.float32)
    m.vertices.foreach_get('co',p.ravel())
    transform=np.asarray(ob.matrix_world)
    world=p@transform[:3,:3].T+transform[:3,3]
    assert abs(world[:,2].min())<1.e-6
    info=dict(sha=sha,vertices=len(p),triangles=len(m.loop_triangles),size=list(ob.dimensions),
              colors=list(m.color_attributes.keys()),uv=list(m.uv_layers.keys()),images=len(images))
    print('READ_OK',info)
    Path(log).write_text(json.dumps(info,indent=2))
else:raise ValueError(mode)
