"""Read the actual release armature, retaining the zero-based timing contract."""
import sys,json
from pathlib import Path
import bpy,numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'spitter01'))
import model
root=Path(sys.argv[-1])
data=json.loads((root.parent/'Spitter01/Final/Markers.json').read_text('utf8'))
rig=bpy.data.objects['Spitter']
scene=bpy.context.scene
assert scene.render.fps==60 and len(rig.data.bones)==10
audit={}
for clip,meta in data['clips'].items():
    model.activate(rig,clip)
    assert meta['ticks']==model.LENGTHS[clip]==scene.frame_end-1
    audit[clip]=[]
    for tick in range(meta['ticks']+1):
        scene.frame_set(tick+1)
        p,d=model.muzzle(rig)
        audit[clip].append([tick,*p.tolist(),*d.tolist(),float(rig.pose.bones['Valve']['Petals'])])
    for event in meta.get('nozzle',[]):
        q=audit[clip][event['tick']]
        assert np.max(np.abs(np.array(event['position']+event['direction'])-q[1:7]))<1e-5
        event['position']=q[1:4];event['direction']=q[4:7]
    assert len(meta.get('nozzle',[]))==(16 if clip.startswith('Spit')else 0)
data['revision']='spitter02'
(root/'Markers.json').write_text(json.dumps(data,indent=2))
(root/'pose.json').write_text(json.dumps(audit))
print("MARKERS OK")
