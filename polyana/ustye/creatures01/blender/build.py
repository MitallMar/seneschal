"""Fresh Blender process only. See forge/plan.py for the input layout."""
from pathlib import Path
import sys
import json
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

source, out = map(Path,sys.argv[-2:])
plan=json.loads((source/"plan.json").read_text(encoding="utf-8"))
spec=plan["spec"]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.fps=spec["rate"]["bake"]
scene.render.fps_base=1.
bpy.context.preferences.edit.use_global_undo=False
bpy.context.preferences.filepaths.save_version=0
mesh=np.load(source/"mesh.npz")
poses=np.load(source/"poses.npz")
bones=plan["bones"]


def skeleton():
    data=bpy.data.armatures.new(spec["key"]+"_rig")
    obj=bpy.data.objects.new("Rig",data)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.show_in_front=True
    data.display_type="STICK"
    bpy.ops.object.mode_set(mode="EDIT")
    for name,row in bones.items():
        bone=data.edit_bones.new(name)
        bone.head=row["head"]
        bone.tail=row["tail"]
        if row["parent"]:
            bone.parent=data.edit_bones[row["parent"]]
        bone.use_connect=False
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def material():
    mat=bpy.data.materials.new("Salt | "+spec["title"])
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    shader=nodes.get("Principled BSDF")
    group=bpy.data.node_groups.new("glTF Material Output","ShaderNodeTree")
    group.interface.new_socket(name="Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
    extra=nodes.new("ShaderNodeGroup")
    extra.node_tree=group
    extra.location=(-170,-640)
    for name,y in (("BaseColor",340),("Normal",-380),("ORM",-50)):
        image=bpy.data.images.load(str(source/(name+".png")))
        image.colorspace_settings.name="sRGB" if name=="BaseColor" else "Non-Color"
        image.pack()
        image.filepath_raw="//"+name+".png"
        tex=nodes.new("ShaderNodeTexImage")
        tex.image=image
        tex.location=(-870,y)
        if name=="BaseColor":
            link(tex.outputs["Color"],shader.inputs["Base Color"])
            color=tex
        elif name=="Normal":
            node=nodes.new("ShaderNodeNormalMap")
            node.location=(-470,y)
            link(tex.outputs["Color"],node.inputs["Color"])
            link(node.outputs["Normal"],shader.inputs["Normal"])
        else:
            split=nodes.new("ShaderNodeSeparateColor")
            split.location=(-480,y)
            link(tex.outputs["Color"],split.inputs[0])
            link(split.outputs[0],extra.inputs[0])
            link(split.outputs[1],shader.inputs["Roughness"])
            link(split.outputs[2],shader.inputs["Metallic"])
    nodes.active=color
    return mat


def skin(rig):
    data=bpy.data.meshes.new("Surface")
    sizes=mesh["sizes"]
    faces=np.split(mesh["indices"],np.cumsum(sizes)[:-1])
    data.from_pydata(mesh["vertices"].tolist(),[],[f.tolist() for f in faces])
    uv=data.uv_layers.new(name="Mineral")
    uv.data.foreach_set("uv",mesh["uv"].astype("f").ravel())
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert min(f.calc_area() for f in bm.faces)>1e-10
    for f in bm.faces:
        f.smooth=True
    bm.to_mesh(data)
    bm.free()
    data.update()
    assert not data.validate(verbose=True)
    data.calc_loop_triangles()
    assert len(data.loop_triangles)==plan["measure"]["triangles"]
    obj=bpy.data.objects.new("Body",data)
    bpy.context.collection.objects.link(obj)
    obj.parent=rig
    w=mesh["weights"]
    for j,key in enumerate(bones):
        group=obj.vertex_groups.new(name=key)
        one=np.flatnonzero(w[:,j]==1)
        if len(one):
            group.add(one.tolist(),1.,"REPLACE")
        for i in np.flatnonzero((w[:,j]>0)&(w[:,j]<1)):
            group.add([int(i)],float(w[i,j]),"REPLACE")
    obj.modifiers.new("Skin","ARMATURE").object=rig
    data.materials.append(material())
    return obj


def animate(rig):
    anim=rig.animation_data_create()
    mats=np.array([rig.data.bones[name].matrix_local for name in bones],dtype=float)
    inv=np.linalg.inv(mats)
    parents=[list(bones).index(r["parent"]) if r["parent"] else -1 for r in bones.values()]
    for name,clip in plan["clips"].items():
        action=bpy.data.actions.new(name)
        action.use_fake_user=True
        anim.action=action
        motion=poses[name]
        units=np.concatenate([motion,np.broadcast_to(np.eye(4),(len(motion),1,4,4))],axis=1)
        local=inv@np.linalg.inv(units[:,parents])@motion@mats
        for j,k in enumerate(bones):
            bone=rig.pose.bones[k]
            bone.rotation_mode="QUATERNION"
            prev=None
            for i,vals in enumerate(local[:,j]):
                q=Matrix(vals).to_quaternion().normalized()
                if prev is not None:
                    q.make_compatible(prev)
                prev=q.copy()
                bone.rotation_quaternion=q
                bone.location=vals[:3,3]
                bone.keyframe_insert("rotation_quaternion",frame=i+1,group=k)
                bone.keyframe_insert("location",frame=i+1,group=k)
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for p in curve.keyframe_points:
                            p.interpolation="LINEAR"
        anim.action=None
    first=next(iter(plan["clips"]))
    anim.action=bpy.data.actions[first]
    scene.frame_start=1
    scene.frame_end=plan["clips"][first]["frames"]+1
    scene.frame_set(1)


rig=skeleton()
obj=skin(rig)
animate(rig)
for area in bpy.context.screen.areas:
    if area.type=="VIEW_3D":
        view=area.spaces.active
        view.shading.type="SOLID"
        view.shading.color_type="TEXTURE"
        view.overlay.show_overlays=False
        view.region_3d.view_distance=4.6
        view.region_3d.view_location=(0,-.28,.72)
        view.region_3d.view_rotation=Vector((.95,1.58,-.98)).to_track_quat("-Z","Y")
bpy.context.view_layer.objects.active=rig
obj.select_set(True)
rig.select_set(True)
assert not (out/"body.blend").exists() and not (out/"body.glb").exists()
bpy.ops.wm.save_as_mainfile(filepath=str(out/"body.blend"),compress=True,relative_remap=False)
bpy.ops.export_scene.gltf(filepath=str(out/"body.glb"),export_format="GLB",export_yup=True,export_skins=True,
    export_animations=True,export_animation_mode="ACTIONS",export_frame_range=False,export_force_sampling=True,
    export_frame_step=1,export_vertex_color="NONE",export_anim_slide_to_zero=True,export_optimize_animation_size=False,
    export_morph=False,export_rest_position_armature=True,export_extras=False)
print("CREATURE_BUILD_OK")
