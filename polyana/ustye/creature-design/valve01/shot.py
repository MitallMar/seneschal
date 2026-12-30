"""Blender head camera. The two Godot views use the same timeline."""
import sys,json,time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from valve import *
sys.path.insert(0,str(HERE.parents[2]/'tools'/'capture01'))
import blender_capture,frame
dst=Path(sys.argv[-2])/sys.argv[-1]/'head'
dst.mkdir(exist_ok=False)
s=bpy.context.scene
r=bpy.data.objects['Spitter']
light.device(s)
s.render.use_compositing=False
s.render.resolution_percentage=100
s.render.resolution_x=s.render.resolution_y=820
s.render.film_transparent=True
s.render.use_persistent_data=True
s.cycles.samples=17
light.aim(s,20,11,1.31,(0.,-.45,1.15))
model.activate(r,'Spit')
for tick in range(0,216,2):
    s.frame_set(tick+1)
    p=dst/('%03d.png'%tick)
    light.render(s,p)
    if tick in (0,38,64,78,88,92,98,106,120,176,214):
        meta=blender_capture.snapshot(s,scene_id='Valve01',take='Head',seconds=tick/60,
            conditions=dict(light='studio',exposure=0,post='AgX',warmup=0,lod=1,clip='Spit'),objects=['Spitter'])
        frame.save(p,meta)
