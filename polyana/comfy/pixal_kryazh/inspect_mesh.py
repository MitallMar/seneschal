"""Read the raw Pixal GLB, measure, take clay views. Never export altered geometry."""
import sys,json,time,math,hashlib
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

root=Path(sys.argv[-1])
report=json.loads((root/"measurement.json").read_text())
src=root/report["file"]
before=hashlib.sha256(src.read_bytes()).hexdigest()
assert before==report["sha256"]
bpy.ops.wm.read_factory_settings(use_empty=True)
t=time.perf_counter()
bpy.ops.import_scene.gltf(filepath=str(src))
elapsed=time.perf_counter()-t
objs=[o for o in bpy.context.scene.objects if o.type=="MESH"]
count=0
cloud=[]
for ob in objs:
    m=ob.data
    m.calc_loop_triangles()
    count+=len(m.loop_triangles)
    p=np.empty(len(m.vertices)*3,np.float32)
    m.vertices.foreach_get("co",p)
    a=np.asarray(ob.matrix_world)
    cloud.append(p.reshape(-1,3)@a[:3,:3].T+a[:3,3])
p=np.concatenate(cloud)
assert len(p)>0 and count>0 and np.isfinite(p).all()
info=dict(meshes=len(objs),vertices=len(p),triangles=count,import_seconds=round(elapsed,3),
          extents=np.ptp(p,axis=0).round(5).tolist())
print("READ_OK",info,flush=True)
(root/"read.json").write_text(json.dumps(info,indent=2))
s=bpy.context.scene
s.render.engine="BLENDER_WORKBENCH"
s.display.render_aa="8"
sh=s.display.shading
sh.light="STUDIO"
sh.studio_light="paint.sl"
sh.color_type="SINGLE"
sh.single_color=(.66,.56,.45)
sh.show_cavity=True
sh.cavity_type="WORLD"
sh.curvature_ridge_factor=1.2
sh.curvature_valley_factor=1.4
sh.show_object_outline=False
s.world=bpy.data.worlds.new("Background")
s.world.color=(.047,.062,.07)
s.render.film_transparent=False
s.render.resolution_x=1152
s.render.resolution_y=896
s.render.resolution_percentage=100
s.render.image_settings.file_format="PNG"
bpy.ops.object.camera_add()
cam=bpy.context.object
cam.data.type="ORTHO"
s.camera=cam
for name,yaw,elev in [("hero",.766,.427),("front",0,.064),("side",math.pi/2,.014),("rear",math.pi,.079),("top",0,1.562),("below",0,-1.562)]:
    dx,dy=math.sin(yaw), math.cos(yaw)
    a,b=math.sin(elev),math.cos(elev)
    axes=np.array([[dy,dx,0],[-dx*a,dy*a,b],[dx*b,-dy*b,a]])
    flat=p@axes.T
    pivot=axes.T@(.5*(flat.min(0)+flat.max(0)))
    cam.location=pivot+axes[2]*8
    cam.rotation_euler=Vector(-axes[2]).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=max(np.ptp(flat[:,0]),np.ptp(flat[:,1])*1152/896)/.89
    s.render.filepath=str(root/(name+".png"))
    bpy.ops.render.render(write_still=True)
assert hashlib.sha256(src.read_bytes()).hexdigest()==before
print("PREVIEW_OK")
