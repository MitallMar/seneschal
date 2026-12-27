"""Create independently usable Blender and GLB deliveries, with all maps packed."""
from pathlib import Path
import bpy,json,sys,struct
work,key,rev=sys.argv[-3:]
folder=Path(work)/key/rev
assert not (folder/(key+".blend")).exists()
bpy.ops.wm.open_mainfile(filepath=str(folder/"base.blend"),load_ui=False,use_scripts=False)
scene=bpy.context.scene
ob,=[o for o in scene.objects if o.type=="MESH"]
rig=ob.find_armature()
tint=ob.data.materials[0]
nodes=tint.node_tree.nodes
link=tint.node_tree.links.new
shader=nodes.get("Principled BSDF")
for n in list(nodes):
    if n.type=="VERTEX_COLOR":
        nodes.remove(n)
group=bpy.data.node_groups.new("glTF Material Output","ShaderNodeTree")
group.interface.new_socket(name="Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
extra=nodes.new("ShaderNodeGroup")
extra.node_tree=group
extra.location=(-150,-640)
for label,y in [("BaseColor",340),("Normal",-380),("ORM",-50)]:
    image=bpy.data.images.load(str(folder/(label+".png")))
    image.colorspace_settings.name="sRGB" if label=="BaseColor" else "Non-Color"
    image.pack()
    image.filepath="//"+label+".png"
    tex=nodes.new("ShaderNodeTexImage")
    tex.image=image
    tex.location=(-870,y)
    if label=="BaseColor":
        link(tex.outputs["Color"],shader.inputs["Base Color"])
    elif label=="Normal":
        nm=nodes.new("ShaderNodeNormalMap")
        nm.location=(-470,y)
        link(tex.outputs["Color"],nm.inputs["Color"])
        link(nm.outputs["Normal"],shader.inputs["Normal"])
    else:
        split=nodes.new("ShaderNodeSeparateColor")
        split.location=(-470,y)
        link(tex.outputs["Color"],split.inputs["Color"])
        link(split.outputs[0],extra.inputs[0])
        link(split.outputs[1],shader.inputs["Roughness"])
        link(split.outputs[2],shader.inputs["Metallic"])
for a in bpy.context.screen.areas:
    if a.type=="VIEW_3D":
        sp=a.spaces.active
        sp.shading.type="SOLID"
        sp.shading.color_type="TEXTURE"
        sp.overlay.show_overlays=False
        from mathutils import Vector
        sp.region_3d.view_distance=4.2
        sp.region_3d.view_location=(0,-.34,.66)
        sp.region_3d.view_rotation=Vector((.85,2,-1.23)).to_track_quat("-Z","Y")
nodes.active=next(n for n in nodes if n.type=="TEX_IMAGE" and n.image.name.startswith("Base"))
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
ob.select_set(True)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/(key+".blend")),compress=True)
path=folder/(key+".glb")
bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",export_yup=True,export_skins=True,
                 export_animations=True,export_animation_mode="ACTIONS",export_frame_range=False,
                 export_force_sampling=True,export_frame_step=1,export_vertex_color="NONE",
                 export_anim_slide_to_zero=True,export_optimize_animation_size=True,
                 export_morph=False,export_rest_position_armature=True,export_extras=False)
raw=path.read_bytes()
g=json.loads(raw[20:20+struct.unpack_from("<I",raw,12)[0]])
p,=g["meshes"][0]["primitives"]
info=json.loads((folder/"motion.json").read_text())
print("GLB",key,len(g["skins"][0]["joints"]),len(g["images"]),[(a["name"],len(a["channels"])) for a in g["animations"]],p["attributes"])
assert len(g["skins"][0]["joints"])==34 and len(g["images"])==3
assert {a["name"] for a in g["animations"]}==set(info["clips"])
assert "occlusionTexture" in g["materials"][0] and "normalTexture" in g["materials"][0]
assert "COLOR_0" not in p["attributes"] and len(g["meshes"])==1
assert all("uri" not in a for a in g["images"])
print("BUNDLE_OK",key,len(raw))
