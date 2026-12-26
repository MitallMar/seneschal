"""Review a shelf of Blender sources at production scale on CPU."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
sc=bpy.context.scene
d=Path(sys.argv[sys.argv.index('--')+1]);d.mkdir(parents=True,exist_ok=False)
cam=sc.camera
lights=[(ob,ob.location.copy()) for ob in sc.objects if ob.type=='LIGHT']
sc.render.threads_mode='FIXED'
sc.render.threads=2
sc.cycles.device='CPU'
sc.cycles.samples=4
sc.render.resolution_percentage=85
for code in sys.argv[sys.argv.index('--')+2:]:
    col=bpy.data.collections[code]
    for obj in sc.objects:
        if obj.type=='MESH':obj.hide_render=col not in obj.users_collection
    bounds=[obj.matrix_world@Vector(p) for obj in col.objects for p in obj.bound_box]
    low=Vector([min(p[k] for p in bounds) for k in range(3)])
    high=Vector([max(p[k] for p in bounds) for k in range(3)])
    center=(low+high)*.5
    for ob,origin in lights:ob.location=origin+center
    for label,delta,span in [('top',(2,-9,10),6.5),('near',(-3,-8,3.8),6.5),('macro',(.1,-2,1.3),1.25)]:
        cam.location=center+Vector(delta)
        focal=center.copy()
        if label=='macro' and code=='G03':focal+=Vector((.36,-1.19,-.45))
        cam.rotation_euler=(focal-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=span
        sc.render.filepath=str(d/f'{code}_{label}.png')
        bpy.ops.render.render(write_still=True)
