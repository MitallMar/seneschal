import bpy,math,json
from pathlib import Path
from mathutils import Quaternion,Vector
w=Path(bpy.data.filepath).parent
def show():
    s=bpy.context.scene
    o=s.objects.get('Anna8K_Body')
    info=[(a.name,a.type,a.visible_get(),list(a.dimensions),len(a.data.vertices) if a.type=='MESH' else 0) for a in s.objects]
    (w/'blender.json').write_text(json.dumps(info))
    if o is None: return
    o.hide_set(False)
    for a in bpy.context.selected_objects:a.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active=o
    for area in bpy.context.screen.areas:
        if area.type!='VIEW_3D':continue
        sp=area.spaces.active
        sp.overlay.show_overlays=False
        sp.shading.type='MATERIAL'
        sp.shading.use_scene_world=False
        sp.shading.use_scene_lights=False
        sp.shading.studio_light='studio.exr'
        sp.shading.studiolight_background_alpha=0.0
        region=next(r for r in area.regions if r.type=='WINDOW')
        with bpy.context.temp_override(area=area,region=region):
            sp.region_3d.view_rotation=Quaternion((1,0,0),math.pi/2)
            sp.region_3d.view_perspective='ORTHO'
            bpy.ops.view3d.view_selected(use_all_regions=False)
        area.tag_redraw()
    (w/'view.txt').write_text(str((o.name,list(o.dimensions),o.visible_get(),[s.name for s in o.material_slots],[(i.name,bpy.path.abspath(i.filepath))for i in bpy.data.images if i.filepath and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists()])))
bpy.app.timers.register(show,first_interval=1.5)
