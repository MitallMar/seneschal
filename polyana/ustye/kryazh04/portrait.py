"""Neutral studio in Blender, one fixed game pose. No deformation of the source concept."""
from pathlib import Path
import math
import sys
import bpy
import numpy as np
from mathutils import Vector

src,output,size,mode,values=sys.argv[-5:]
dst=Path(output)
src=Path(src)
size=int(size)
bpy.ops.wm.open_mainfile(filepath=str(src/"body.blend"),load_ui=False,use_scripts=False)
scene=bpy.context.scene
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
ob,=[o for o in scene.objects if o.type=="MESH"]
mat=ob.data.materials[0]
mat.node_tree.nodes.get("Principled BSDF").inputs["Specular IOR Level"].default_value=.22
if (src/"BaseColor.png").is_file():
    for node in mat.node_tree.nodes:
        if node.type=="TEX_IMAGE":
            label=node.image.name.split(".")[0]
            im=bpy.data.images.load(str(src/(label+".png")),check_existing=False)
            im.colorspace_settings.name="sRGB" if label=="BaseColor" else "Non-Color"
            im.pack()
            im.filepath_raw="//"+label+".png"
            node.image=im
    for im in list(bpy.data.images):
        if im.users==0 and im.type=="IMAGE":
            bpy.data.images.remove(im)
scene.render.engine="CYCLES"
pref=bpy.context.preferences.addons["cycles"].preferences
pref.refresh_devices()
if any(d.type=="OPTIX" for d in pref.devices):
    pref.compute_device_type="OPTIX"
    for d in pref.devices:
        d.use=d.type=="OPTIX"
    scene.cycles.device="GPU"
scene.cycles.samples=48 if size>=1500 else 14
scene.cycles.max_bounces=4
scene.cycles.use_denoising=True
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=-.82
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
world=bpy.data.worlds.new("Soft overcast")
scene.world=world
world.use_nodes=True
sky=world.node_tree.nodes["Background"]
sky.inputs[0].default_value=(.85,.88,1.,1.)
sky.inputs[1].default_value=.352
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002))
stage=bpy.context.object
stage.name="Warm ground"
base=bpy.data.materials.new("Limestone")
base.use_nodes=True
diffuse=base.node_tree.nodes["Principled BSDF"]
diffuse.inputs['Base Color'].default_value=(.87,.83,.76,1.)
diffuse.inputs['Roughness'].default_value=.94
diffuse.inputs["Emission Color"].default_value=(.82,.77,.71,1.)
diffuse.inputs["Emission Strength"].default_value=.32
stage.data.materials.append(base)


def light(name,position,energy,size,color,aim):
    lamp=bpy.data.lights.new(name,"AREA")
    lamp.energy=energy
    lamp.shape="DISK"
    lamp.size=size
    lamp.color=color
    obj=bpy.data.objects.new(name,lamp)
    scene.collection.objects.link(obj)
    obj.location=position
    obj.rotation_euler=(Vector(aim)-obj.location).to_track_quat("-Z","Y").to_euler()


light("Warm key",(-3.7,-4.71,6.32),842,2.77,(1.,.876,.726),(0,-.55,1.3))
light("Cool flank",(4.8,-1.7,4.23),303,3.8,(.824,.889,1.),(0,0,1.01))
light("Back edge",(1.06,4.3,5.25),770,3.24,(1.,.899,.761),(0,.2,1.15))
cam=bpy.data.cameras.new("Study")
lens=bpy.data.objects.new("Camera",cam)
scene.collection.objects.link(lens)
scene.camera=lens
cam.type="ORTHO"
bpy.context.view_layer.update()
deg=bpy.context.evaluated_depsgraph_get()
vertices=np.array([v.co[:] for v in ob.evaluated_get(deg).data.vertices])
if mode=="studio":
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    sub=ob.modifiers.new("Close inspection","SUBSURF")
    sub.levels=1
    sub.render_levels=2
    sub.uv_smooth="PRESERVE_BOUNDARIES"
    height=bpy.data.images.load(str(src/"Height16.png"))
    height.colorspace_settings.name="Non-Color"
    height.pack()
    height.filepath_raw="//Height16.png"
    tex=bpy.data.textures.new("Skin relief","IMAGE")
    tex.image=height
    disp=ob.modifiers.new("Contour relief","DISPLACE")
    disp.texture=tex
    disp.texture_coords='UV'
    disp.uv_layer=ob.data.uv_layers.active.name
    disp.strength=.063
    disp.mid_level=.5
    # In the dense sculpt the relief has moved into real geometry.
    for node in mat.node_tree.nodes:
        if node.type=="NORMAL_MAP":
            node.inputs["Strength"].default_value=0.
    scene.cycles.samples=52
for no,coords in enumerate(values.split(";")):
    bearing,angle,fill=map(float,coords.split(","))
    dx=math.sin(bearing)
    dy=math.cos(bearing)
    el=math.sin(angle)
    c=math.cos(angle)
    axes=np.array([[dy,dx,0],[-dx*el,dy*el,c],[c*dx,-c*dy,el]])
    flat=vertices@axes.T
    pivot=axes.T@(.5*(flat.min(0)+flat.max(0)))
    lens.location=pivot+axes[2]*18
    lens.rotation_euler=Vector(-axes[2]).to_track_quat("-Z","Y").to_euler()
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.765)
    cam.ortho_scale=max(np.ptp(flat[:,0]),np.ptp(flat[:,1])/.765)/fill
    scene.render.filepath=str(dst/(str(no)+".png"))
    if mode=="studio" and no==0:
        bpy.ops.wm.save_as_mainfile(filepath=str(dst/"Sculpt.blend"),compress=True,relative_remap=False)
    bpy.ops.render.render(write_still=True)
print("PORTRAIT_OK")
