"""Camera tests and unmodified animation frames. Use one fixed rig per take."""
import sys,bpy,math,time
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
sys.path.insert(0,str(src.parents[2]/'tools'/'capture01'))
from sac import *
from review import device
from build import setcam
import blender_capture,frame
import argparse
p=argparse.ArgumentParser()
p.add_argument('folder',type=Path)
p.add_argument('take')
p.add_argument('--angle',type=int,default=0)
p.add_argument('--samples',type=int,default=20)
p.add_argument('--frames',type=int,nargs=2,default=(0,270))
p.add_argument('--step',type=int,default=1)
p.add_argument('--preview',action='store_true')
p.add_argument('--marks',action='store_true')
p.add_argument('--half',action='store_true')
p.add_argument('--compact',action='store_true')
c=p.parse_args(sys.argv[sys.argv.index('--')+1:])
s=bpy.context.scene
device(s)
s.render.use_compositing=False
s.cycles.samples=c.samples
s.render.resolution_percentage=100
s.render.resolution_x,s.render.resolution_y=(1344,516) if c.preview else (2880,1104)
if c.compact:
    # Compare one compressed reconstruction to the full bake in the same scene.
    left=next(o for o in s.objects if o.get('Panel')=='A' and o.data.shape_keys)
    with bpy.data.libraries.load(str(Path(bpy.data.filepath).parent/'Compact4.blend')) as (srcdata,dstdata):
        dstdata.meshes=[m for m in srcdata.meshes if m.startswith('Плевун | Формы')]
    assert len(dstdata.meshes)==1
    left.data=dstdata.meshes[0]
    assert len(left.data.shape_keys.key_blocks)==5
    left.name='A | Four pressure targets'
    s.render.resolution_x=1440;s.render.resolution_y=552
if c.angle:
    eyes=[None,.68*D+V+.30*U,.12*D+V+.48*U,1.3*D+V+.05*U,
          .46*D+V+.29*U,.29*D+V+.17*U]
    eye=eyes[c.angle]
    side=setcam(s,eye,.20*D,2.72)
    for o in s.objects:
        if 'Panel' in o:o.location=side*(.68 if o['Panel']=='B' else -.68)
out=Path(bpy.data.filepath).parent/c.take
out.mkdir(exist_ok=False)
def snap(f):
    file=out/('%04d.png'%f)
    frac=.5 if c.half else 0.
    s.frame_set(f+1,subframe=frac)
    s.render.filepath=str(file)
    bpy.ops.render.render(write_still=True)
    if f in [0,38,76,138,145,153,162,168,173,186,238,270] or c.preview:
        meta=blender_capture.snapshot(s,scene_id='M6/Bellows01',take=c.take,seconds=(f+frac)/60,
           conditions=dict(light='fixed sun 4',exposure=s.view_settings.exposure,post='AgX',warmup=36,lod='Subdivision 2'),
           objects=['A Four targets' if c.compact else 'A Morph','B Blender Cloth'])
        frame.save(file,meta)
start=time.monotonic()
for f in ([0,145,173] if c.marks else range(c.frames[0],c.frames[1]+1,c.step)):
    snap(f)
print('take',c.take,round(time.monotonic()-start,1),flush=True)
