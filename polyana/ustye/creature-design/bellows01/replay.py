"""Re-solve the live modifier after reopening the driver. No rig scripts."""
import bpy,numpy as np,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sac import *
root=Path(bpy.data.filepath).parent
cfg=json.loads((root/'settings.json').read_text())
s=bpy.context.scene
ob=next(o for o in s.objects if o.type=='MESH')
mod=ob.modifiers[0]
assert mod.type=='CLOTH' and mod.settings.use_pressure and mod.collision_settings.use_self_collision
ref=np.load(root/'solution.npz')['xyz']
xyz=[]
for f in range(1,s.frame_end+1):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    if f>cfg['warm']:
        xyz.append(verts(ob.evaluated_get(dg).data)/cfg['scale'])
q=np.array(xyz)
err=np.linalg.norm(q-ref,axis=2)
m=dict(samples=len(q),max_dist=float(err.max()),rms=float(np.mean(err**2)**.5),
       max_extent_error=float(abs((q@D).max(axis=1)-(ref@D).max(axis=1)).max()))
print('REPLAY',m)
(root/'replay.json').write_text(json.dumps(m))
