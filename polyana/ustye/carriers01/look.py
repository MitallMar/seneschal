"""Close visual checks of the saved, packed production mesh. Temporary scene in memory only."""
import bpy,sys
from pathlib import Path
from math import sin,cos,radians
from mathutils import Vector as V

work,key,rev,spec,size=sys.argv[-5:]
folder=Path(work)/key/rev
bpy.ops.wm.open_mainfile(filepath=str(folder/(key+".blend")),load_ui=False,use_scripts=False)
scene=bpy.context.scene
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
scene.render.engine="CYCLES"
scene.cycles.samples=6 if int(size)<1100 else 14
scene.cycles.use_denoising=True
scene.cycles.max_bounces=2
scene.render.resolution_x=int(size)
scene.render.resolution_y=int(size)*3//4
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGB"
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
world=bpy.data.worlds.new("Sky")
world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(.24,.31,.41,1.)
world.node_tree.nodes["Background"].inputs[1].default_value=.48
scene.world=world
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.0005))
floor=bpy.context.object
mat=bpy.data.materials.new("Slate")
mat.use_nodes=True
mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.072,.083,.086,1.)
mat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.92
mat.diffuse_color=(.089,.115,.132,1)
floor.data.materials.append(mat)
def light(loc,energy,color,radius):
    bpy.ops.object.light_add(type="AREA",location=loc)
    ob=bpy.context.object
    ob.data.energy=energy
    ob.data.color=color
    ob.data.shape="DISK"
    ob.data.size=radius
    ob.rotation_euler=(V((0,0,.5))-V(loc)).to_track_quat("-Z","Y").to_euler()
light((-3.75,-1.7,5.75),570,(1,.82,.65),3.7)
light((1.,4.,4.7),580,(.74,.81,1.),3.)
light((3.,-4.1,2.4),186,(1,.83,.68),2.5)
bpy.ops.object.camera_add()
cam=bpy.context.object
scene.camera=cam
cam.data.type="ORTHO"
for item in spec.split(","):
    label,t,yaw,tilt,span=item.split(":")
    rig.animation_data.action=bpy.data.actions[key+"_"+label]
    scene.frame_set(1+int(t))
    a,b=radians(float(yaw)),radians(float(tilt))
    target=V((0,-.32,.68))
    cam.location=target+V((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))*7
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=float(span)
    dest=folder/(label+t+"_"+yaw+"_"+tilt+".png")
    scene.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)
    print("SHOT",dest.name,flush=True)
