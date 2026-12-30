"""Only for two takes with identical scene, camera and materials differing in vertex keys."""
import sys,bpy,numpy as np,json
from pathlib import Path
src,dst=map(Path,sys.argv[-2:])
with bpy.data.libraries.load(str(src/'Ambush.blend'),link=False) as (source,other):
    names=source.meshes[:]
    other.meshes=names[:]
changed=set()
def xyz(x):
    y=np.empty(len(x)*3,dtype='f')
    x.foreach_get('co',y);return y
for k,mesh in zip(names,other.meshes):
    new=bpy.data.meshes[k]
    assert np.array_equal(xyz(mesh.vertices),xyz(new.vertices))
    assert [p.vertices[:] for p in mesh.polygons]==[p.vertices[:]for p in new.polygons]
    if not mesh.shape_keys:continue
    for i,(before,after) in enumerate(zip(mesh.shape_keys.key_blocks,new.shape_keys.key_blocks,strict=True)):
        if not np.array_equal(xyz(before.data),xyz(after.data)):changed.add(i)
def spans(seq):
    runs=[]
    for n in sorted(seq):
        if not runs or runs[-1][1]!=n:runs.append([n,n+1])
        else:runs[-1][1]+=1
    return runs
# Linear interpolation in the half-speed pass needs both neighboring samples.
frames=[]
for i in range(840):
    j=i if i<360 else 95+(i-360)/2
    if int(j) in changed or int(np.ceil(j)) in changed:frames.append(i)
print('CHANGES',spans(changed),'FRAMES',len(frames),spans(frames))
(dst/'Delta.json').write_text(json.dumps(frames))
