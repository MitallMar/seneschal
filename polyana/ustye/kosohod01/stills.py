"""One identical Cycles camera on a reopened 4K sculpt and game mesh."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from studio import *
src,dst=map(Path,sys.argv[-2:])
dst.mkdir(exist_ok=False,parents=True)
for path in sorted(src.glob('*/*.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    key=path.stem[:3]
    fl=bpy.data.objects['Floor']
    if 'game' in path.stem:
        rig,=[o for o in s.objects if o.type=='ARMATURE']
        rig.data.pose_position='REST'
    s.cycles.samples=10
    s.render.resolution_x=1440
    s.render.resolution_y=1080
    s.render.resolution_percentage=100
    angle(s.camera,fl,(0,-.153,.275),-22,27,1.94)
    s.render.filepath=str(dst/(path.stem+'.png'))
    bpy.ops.render.render(write_still=True)
    print('STILL',path.stem,flush=True)
