"""Blender background. Use original world frame, no per-result rescaling."""
import bpy, json, sys
from mathutils import Vector
from pathlib import Path
root=Path("outputs/pack01").resolve()
cases=sys.argv[sys.argv.index("--")+1:]
for i in cases:
    dest=root/i

    info=dict(center=[0,0,0],ortho=1.24,axes={"F":(0,-1,0),"B":(0,1,0),"L":(1,0,0),"R":(-1,0,0),"S":(.72,1,.4),"T":(0,0,1)})
    folder=dest
    folder.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    glb=root/(i+".glb")
    assert bpy.ops.import_scene.gltf(filepath=str(glb))=={"FINISHED"}
    bpy.context.view_layer.update()
    obj,=[ob for ob in scene.objects if ob.type=="MESH"]
    mesh=obj.data
    bb=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    center=Vector(info["center"])
    assert (sum(bb,Vector())/8-center).length<info["ortho"]*.05
    assert max(obj.dimensions)<info["ortho"] and max(obj.dimensions)>info["ortho"]*.65
    for p in mesh.polygons: p.use_smooth=True
    if mesh.has_custom_normals:
        bpy.context.view_layer.objects.active=obj
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bpy.ops.object.camera_add()
    scene.camera=cam=bpy.context.object
    cam.data.type="ORTHO"
    cam.data.ortho_scale=info["ortho"]
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.render_aa="16"
    sh=scene.display.shading
    sh.light,sh.studio_light,sh.color_type="STUDIO","paint.sl","SINGLE"
    sh.single_color=(.61,.59,.56)
    sh.show_cavity,sh.cavity_type=True,"WORLD"
    sh.cavity_ridge_factor,sh.cavity_valley_factor=.45,.55
    sh.show_object_outline=False
    scene.view_settings.view_transform="Standard"
    scene.render.resolution_percentage=100
    scene.render.resolution_x=scene.render.resolution_y=1440
    scene.render.film_transparent=True
    scene.render.image_settings.color_mode="RGBA"
    axes={**info["axes"],"Q":(.62,-.82,.38)}
    for view,axis in axes.items():
        direction=Vector(axis).normalized()
        cam.location=center+direction*4
        cam.rotation_euler=(-direction).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str(folder/(view+".png"))
        bpy.ops.render.render(write_still=True)
    data=dict(triangles=len(mesh.loop_triangles),extent=list(obj.dimensions),center=list(sum(bb,Vector())/8),
              uv=len(mesh.uv_layers),camera_center=list(center),ortho=cam.data.ortho_scale,axes=axes,blender=bpy.app.version_string)
    (folder/"mesh.json").write_text(json.dumps(data,indent=2))
