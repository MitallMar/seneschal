"""Only from Blender in background factory mode. Never save a .blend file."""
import json
import sys
import time
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector

assert bpy.app.background and not bpy.data.filepath
args=sys.argv[sys.argv.index("--")+1:]
model, reference, output, cap = map(Path,args)
sys.dont_write_bytecode=True
sys.path.insert(0,str(cap))
import blender_capture as capture
import frame

data=np.load(reference,allow_pickle=False)
label=model.stem
dog=label=="Hound"
rate=60 if dog else 30
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=rate
sc.render.fps_base=1.
assert bpy.ops.import_scene.gltf(filepath=str(model),bone_heuristic="BLENDER")=={"FINISHED"}
arm,=[a for a in sc.objects if a.type=="ARMATURE"]
ob,=[a for a in sc.objects if a.type=="MESH" and any(m.type=="ARMATURE" for m in a.modifiers)]
assert len(ob.data.polygons)==(26792 if dog else 19686)
for extra in sc.objects:
    if extra.type=="MESH" and extra!=ob:
        extra.hide_render=True
ad=arm.animation_data
ad.use_nla=False
assert len(arm.pose.bones)==(32 if dog else 34)
assert set(data["names"])==set(bpy.data.actions.keys())
maps={node.image.name:node.image for mat in ob.data.materials if mat.node_tree
      for node in mat.node_tree.nodes if node.type=="TEX_IMAGE" and node.image}
print("Textures", list(maps), flush=True)
assert len(maps)>=1
for image in maps.values():
    assert min(image.size)>0 and np.isfinite(image.pixels[0]) and image.has_data, image.name
raw=np.empty((len(ob.data.vertices),3),np.float32)
def vertex(m):
    m.data.vertices.foreach_get("co",raw.ravel())
    w=np.asarray(m.matrix_world)
    x=raw@w[:3,:3].T+w[:3,3]
    return x[:,[0,2,1]]*[1,1,-1]
assert np.max(abs(vertex(ob)-data["x"])) < .00001
def seek(name,t):
    action=bpy.data.actions[name]
    if ad.action!=action:
        ad.action=action
        ad.action_slot=action.slots[0]
    start=round(action.frame_range[0])
    sc.frame_set(start+int(t),subframe=t-int(t))
    return ob.evaluated_get(bpy.context.evaluated_depsgraph_get())

basis=np.zeros((len(raw),len(arm.pose.bones),4))
np.add.at(basis,(np.arange(len(raw))[:,None],data["ids"]),
          data["w"][:,:,None]*np.column_stack([data["x"],np.ones(len(raw))])[:,None,:])
basis=basis.reshape(len(raw),-1)
out=dict(version=bpy.app.version_string,joints=len(arm.pose.bones),vertices=len(raw),
         clips=len(data["names"]),proof={})
for name in data["target"]:
    name=str(name)
    records=[]
    poses=data["clip_"+name]
    for i,pose in enumerate(poses):
        actor=seek(name,i/4)
        actual=vertex(actor)
        expect=basis @ pose[:,:3].transpose(0,2,1).reshape(-1,3)
        records.append(float(np.linalg.norm(actual-expect,axis=1).max()*1000))
    out["proof"][name]=dict(ticks=len(poses),error_key=max(records[::4]),
                            error_all=max(records),peak=int(np.argmax(records)))
    print("READ",name,out["proof"][name],flush=True)
    assert max(records[::4])<.05
(output/"checked.json").write_text(json.dumps(out,indent=2),"utf8")

# A paired control view with stable camera, in local space, with the two relevant legs marked.
name,t=("runTrot",15.25) if dog else ("K02_PivotL",5.0)
seek(name,t)
sc.render.engine="CYCLES"
sc.cycles.device="CPU"
sc.cycles.samples=10
sc.cycles.use_denoising=True
sc.cycles.seed=19
sc.render.use_compositing=False
sc.render.resolution_x=1152
sc.render.resolution_y=720
sc.render.resolution_percentage=100
sc.render.image_settings.file_format="PNG"
sc.render.image_settings.color_mode="RGBA"
sc.render.film_transparent=True
sc.view_settings.view_transform="AgX"
sc.world=bpy.data.worlds.new("Studio")
sc.world.color=(.52,.60,.68)
def light(at,power,size):
    source=bpy.data.lights.new("Softbox","AREA")
    source.energy=power
    source.shape="DISK"
    source.size=size
    obj=bpy.data.objects.new(source.name,source)
    sc.collection.objects.link(obj)
    obj.location=at
    obj.rotation_euler=(Vector((0.,0.,.4))-obj.location).to_track_quat("-Z","Y").to_euler()
light((2.,2.,4.),310,3.)
light((-2.,-2.,3.),240,3.)
light((-2.,2.,2.4),180,2.)
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"))
sc.collection.objects.link(cam)
center=Vector((-.16,0.,.395) if dog else (.48,-.17,.23))
cam.location=center+Vector((-3.,-2.65,1.4) if dog else (1.45,-1.05,3.8))
cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.type="ORTHO"
cam.data.ortho_scale=1.28 if dog else .96
sc.camera=cam
attr=ob.data.color_attributes.new(name="Contact",type="FLOAT_COLOR",domain="POINT")
colors=np.tile(np.array([.20,.23,.26,1],np.float32),(len(raw),1))
colors[data["mark"]==1]=[.012,.56,.67,1]
colors[data["mark"]==2]=[1,.26,.045,1]
attr.data.foreach_set("color",colors.ravel())
mat=bpy.data.materials.new("Inspection")
assert mat.node_tree is not None
tree=mat.node_tree
col=tree.nodes.new("ShaderNodeVertexColor")
col.layer_name=attr.name
tree.links.new(col.outputs["Color"],tree.nodes.get("Principled BSDF").inputs["Base Color"])
ob.data.materials[0]=mat
bpy.context.view_layer.update()
png=output/"contact.png"
meta=capture.snapshot(sc,scene_id="Momentum01/"+label+"/"+name,take="contact",seconds=t/rate,
  conditions=dict(light="Three softboxes",exposure=sc.view_settings.exposure,post="AgX denoise",
                  warmup=0,lod=0,subframe=sc.frame_subframe,pass_name="diagnostic",seed=19),
  objects=[ob.name,arm.name])
sc.render.filepath=str(png)
bpy.ops.render.render(write_still=True)
frame.save(png,meta)
print("MOMENTUM_BLENDER_OK",flush=True)
