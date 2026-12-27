"""Editable shield-only masters. One active collection, original material maps packed."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
def import_piece(path,collection):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=True,merge_vertices=False)
    for o in set(bpy.data.objects)-before:
        if o.type!='MESH':continue
        for parent in list(o.users_collection):parent.objects.unlink(o)
        collection.objects.link(o)
        assert not o.data.validate(verbose=False),o.name
        assert min(f.area for f in o.data.polygons)>1.e-13,o.name
        assert all(m for m in o.data.materials)
        o['part']=o.name.split('.')[0]
def check():
    scene=bpy.context.scene
    live=[c for c in scene.collection.children if not c.hide_viewport]
    assert len(live)==1 and len(scene.collection.children)==4
    for c in scene.collection.children:
        assert len(c.objects)==(5 if 'хват' in c.name else 4),(c.name,len(c.objects))
        assert not c.hide_viewport or c.hide_render
        assert all(len(o.data.polygons)>0 for o in c.objects)
    assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
    print('MASTER_OK',len(bpy.data.objects),len(bpy.data.images))
def make(src,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    for tag in ['detail','lod']:
        for mount in ['grip','twin']:
            label='Лямка и хват' if mount=='grip' else 'Две лямки'
            active=tag=='detail' and mount=='grip'
            c=bpy.data.collections.new(label+' · '+tag)
            scene.collection.children.link(c)
            for name in ['panel',mount]:import_piece(src/tag/(name+'.glb'),c)
            c.hide_viewport=c.hide_render=not active
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=None
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                space.shading.type='MATERIAL'
                region=space.region_3d
                region.view_perspective='ORTHO'
                region.view_distance=1.47
                region.view_location=Vector((0,.06,0))
                region.view_rotation=Vector((.35,-1,-.2)).to_track_quat('-Z','Y')
    bpy.ops.file.pack_all()
    check()
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
if sys.argv[-1]=='check':check()
else:make(Path(sys.argv[-2]),Path(sys.argv[-1]))
