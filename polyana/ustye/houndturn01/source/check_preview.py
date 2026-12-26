"""Compare every preview key and halfway pose to the production animation plus its path."""
import bpy,sys,numpy as np,json
from pathlib import Path
from mathutils import Matrix
root=Path(sys.argv[-1])
book=json.loads((root/'motion.json').read_text())['clips']
sequence=json.loads((root/'sequence.json').read_text())['phases']
names=json.loads((root/'protected.json').read_text())['added']
def load(file):
    global sc,rig,mesh,deps
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.fps=60;sc.render.fps_base=1.
    bpy.ops.import_scene.gltf(filepath=str(root/file),bone_heuristic='BLENDER')
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    mesh,=[o for o in sc.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
    deps=bpy.context.evaluated_depsgraph_get()
def action(key):
    a=bpy.data.actions[key]
    rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0]
    return round(a.frame_range[1])
def pose(i):
    sc.frame_set(i//2,subframe=(i%2)/2)
    obj=mesh.evaluated_get(deps)
    pts=np.empty(3*len(obj.data.vertices),dtype='f')
    obj.data.vertices.foreach_get('co',pts)
    return pts.reshape((-1,3))
def matrix(row):
    t,x,z,yaw=row
    return Matrix.Translation((x,-z,0.))@Matrix.Rotation(yaw,4,'Z')
load('Hound.glb')
target={}
for key in set(names+sequence):
    k=action(key)
    r=book[key]['root']
    assert len(r)==k+1
    frames=[]
    for i in range(2*k+1):
        m=np.asarray(matrix(r[i//2] if i%2==0 else .5*(np.array(r[i//2])+np.array(r[i//2+1]))),dtype='f')
        frames.append(pose(i)@m[:3,:3].T+m[:3,3])
    target[key]=frames
combo=[]
m=Matrix.Identity(4)
for key in sequence:
    a=np.asarray(m,dtype='f')
    for pts in target[key][1 if combo else 0:]:combo.append(pts@a[:3,:3].T+a[:3,3])
    m=m@matrix(book[key]['root'][-1])
target['missTurnStrike']=combo
load('Hound_preview.glb')
assert set(bpy.data.actions.keys())==set(names+['missTurnStrike'])
stats={}
for key in names+['missTurnStrike']:
    n=2*action(key)+1
    assert n==len(target[key])
    err=np.asarray([float(np.linalg.norm(pose(i)-target[key][i],axis=1).max()*1000.) for i in range(n)])
    stats[key]=dict(samples=n,keys_mm=float(err[::2].max()),intermediate_mm=float(err[1::2].max()))
    print(key,n,stats[key],flush=True)
(root.parent/'review'/'preview.json').write_text(json.dumps(stats,indent=2))
assert max(v['keys_mm'] for v in stats.values())<.05
assert max(v['intermediate_mm'] for v in stats.values())<1.
print('PASS',sum(v['samples'] for v in stats.values()))
