"""Render only the missing opposing side from the unchanged, packed Kryazh04 scene."""
from pathlib import Path
import bpy
import sys
import time
import math
import numpy as np
from mathutils import Vector

start=time.perf_counter()
out=Path(sys.argv[-1])
scene=bpy.context.scene
assert scene.camera and scene.camera.data.type=="ORTHO" and scene.frame_current==1
ob,=[o for o in scene.objects if o.type=="MESH" and o.find_armature()]
# Use the original game cage for the camera fit, as in portrait.py, then restore the sculpt.
extras=[m for m in ob.modifiers if m.type in ("SUBSURF","DISPLACE")]
saved=[m.show_viewport for m in extras]
for m in extras:
    m.show_viewport=False
bpy.context.view_layer.update()
points=np.array([v.co[:] for v in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices])
for m,value in zip(extras,saved):
    m.show_viewport=value
bpy.context.view_layer.update()
bearing,angle=-1.570796,.014
x,y=math.sin(bearing),math.cos(bearing)
h,c=math.sin(angle),math.cos(angle)
axes=np.array([[y,x,0],[-x*h,y*h,c],[c*x,-c*y,h]])
flat=points@axes.T
pivot=axes.T@(.5*(flat.min(0)+flat.max(0)))
camera=scene.camera
camera.location=pivot+axes[2]*18
camera.rotation_euler=Vector(-axes[2]).to_track_quat("-Z","Y").to_euler()
camera.data.ortho_scale=max(np.ptp(flat[:,0]),np.ptp(flat[:,1])/.765)/.89
pref=bpy.context.preferences.addons["cycles"].preferences
pref.refresh_devices()
if any(d.type=="OPTIX" for d in pref.devices):
    pref.compute_device_type="OPTIX"
    for d in pref.devices:
        d.use=d.type=="OPTIX"
    scene.cycles.device="GPU"
assert not out.exists()
scene.render.filepath=str(out)
bpy.ops.render.render(write_still=True)
print("RIGHT_OK",round(time.perf_counter()-start,3),out.stat().st_size)
